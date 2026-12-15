import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'models.dart';

class AnalysisApiService {
  AnalysisApiService(this.baseUri);

  final Uri baseUri;
  static const _timeout = Duration(seconds: 30);

  Uri _analysisUri([String? id, bool confirm = false]) => baseUri.replace(
    pathSegments: [
      'api',
      'v1',
      'analyses',
      if (id != null) id,
      if (confirm) 'confirm',
    ],
  );

  Future<String> submitAnalysis(AnalysisRequest request) async {
    final side = request.trackedSide;
    if (side != 'LEFT' && side != 'RIGHT') {
      throw ArgumentError('trackedSide must be LEFT or RIGHT');
    }
    final video = File(request.videoPath);
    final length = await video.length();
    final extension =
        RegExp(r'\.(mp4|mov|avi)$', caseSensitive: false)
            .firstMatch(request.videoName ?? request.videoPath)
            ?.group(1)
            ?.toLowerCase() ??
        'mp4';
    final random = Random.secure();
    final id = List.generate(
      16,
      (_) => random.nextInt(256),
    ).map((byte) => byte.toRadixString(16).padLeft(2, '0')).join();

    final created = _decodeObject(
      await _send(
        'POST',
        _analysisUri(),
        201,
        json: {
          'exercise': request.exercise.toUpperCase(),
          'view': request.view.toUpperCase(),
          'trackedSide': side,
          'videoKey': 'videos/$id.$extension',
        },
      ),
    );
    final analysisId = created['analysisId'] as String;
    final uploadUri = Uri.parse(created['uploadUrl'] as String);
    if (!{'http', 'https'}.contains(uploadUri.scheme) ||
        uploadUri.host.isEmpty) {
      throw const FormatException('Invalid upload URL');
    }
    await _send('PUT', uploadUri, 200, video: video, length: length);
    await _send('POST', _analysisUri(analysisId, true), 200);
    return analysisId;
  }

  Future<Map<String, dynamic>> checkStatus(
    String analysisId,
    AnalysisRequest request,
  ) async {
    final response = _decodeObject(
      await _send('GET', _analysisUri(analysisId), 200),
    );
    switch (response['status']) {
      case 'QUEUED':
        return {'status': 'queued'};
      case 'PROCESSING':
        return {'status': 'processing'};
      case 'FAILED':
        return {
          'status': 'failed',
          'error': response['error'] ?? response['errorMessage'],
        };
      case 'DONE':
        try {
          final result = switch (response['resultJson']) {
            null => response,
            final String json => _decodeObject(json),
            final Map<String, dynamic> object => object,
            _ => throw const FormatException('Invalid resultJson'),
          };
          if (result['repetitionCount'] == null &&
              result['repetitions'] == null) {
            return _invalidResult;
          }
          final repetitions = result['repetitions'] as List? ?? [];
          return {
            'status': 'completed',
            'result': {
              'exercise': request.exercise,
              'view': request.view,
              'assessment': 'completed',
              'repetition_count':
                  result['repetitionCount'] as int? ?? repetitions.length,
              'has_technique_feedback': false,
              'repetitions': [
                for (final (index, rep) in repetitions.indexed)
                  {
                    'index': index + 1,
                    'start_sec': (rep['startMs'] as num) / 1000,
                    'bottom_sec': switch (rep['bottomMs'] as num?) {
                      final bottom? => bottom / 1000,
                      null => null,
                    },
                    'end_sec': (rep['endMs'] as num) / 1000,
                    'assessment': 'completed',
                  },
              ],
            },
          };
        } on FormatException {
          return _invalidResult;
        } on TypeError {
          return _invalidResult;
        }
      default:
        return _invalidResult;
    }
  }

  static const _invalidResult = {
    'status': 'failed',
    'error': 'Сервер вернул результат в неизвестном формате.',
  };

  Map<String, dynamic> _decodeObject(String json) =>
      jsonDecode(json) as Map<String, dynamic>;

  Future<String> _send(
    String method,
    Uri uri,
    int expectedStatus, {
    Map<String, dynamic>? json,
    File? video,
    int? length,
  }) async {
    final client = HttpClient()..connectionTimeout = _timeout;
    try {
      return await (() async {
        final outgoing = await client.openUrl(method, uri);
        outgoing.followRedirects = false;
        outgoing.headers.set('ngrok-skip-browser-warning', 'true');
        if (json != null) {
          final bytes = utf8.encode(jsonEncode(json));
          outgoing.headers.contentType = ContentType.json;
          outgoing.contentLength = bytes.length;
          outgoing.add(bytes);
        } else if (video != null) {
          outgoing.contentLength = length!;
          await outgoing.addStream(video.openRead());
        } else if (method == 'POST') {
          outgoing.contentLength = 0;
        }
        final response = await outgoing.close();
        if (response.statusCode != expectedStatus) {
          throw HttpException('HTTP ${response.statusCode}');
        }
        return utf8.decoder.bind(response).join();
      })().timeout(video == null ? _timeout : const Duration(minutes: 5));
    } finally {
      client.close(force: true);
    }
  }
}
