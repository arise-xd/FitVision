import 'dart:convert';
import 'dart:io';

import 'package:fitvision/analysis_api_service.dart';
import 'package:fitvision/models.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test(
    'Uploads the video, confirms it and decodes analysis statuses',
    () async {
      final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
      addTearDown(() => server.close(force: true));
      final temp = await Directory.systemTemp.createTemp('fitvision_api_test');
      addTearDown(() => temp.delete(recursive: true));
      final file = await File(
        '${temp.path}/recording.mov',
      ).writeAsBytes([0, 1, 255]);
      final baseUri = Uri.parse('http://127.0.0.1:${server.port}');
      final calls = <String>[];
      final ngrokHeaders = <String?>[];
      final statuses = [
        'QUEUED',
        'PROCESSING',
        'DONE',
        'DONE',
        'FAILED',
      ].iterator;
      Map<String, dynamic>? creation;
      List<int>? upload;
      String? uploadContentType;
      int? confirmLength;
      var statusRequests = 0;

      server.listen((request) async {
        calls.add('${request.method} ${request.uri}');
        ngrokHeaders.add(request.headers.value('ngrok-skip-browser-warning'));
        final bytes = await request.expand((chunk) => chunk).toList();
        final response = request.response;
        switch ((request.method, request.uri.path)) {
          case ('POST', '/api/v1/analyses'):
            creation = jsonDecode(utf8.decode(bytes)) as Map<String, dynamic>;
            response.statusCode = 201;
            response.write(
              jsonEncode({
                'analysisId': 'job',
                'uploadUrl': '$baseUri/storage?signature=a%2Bb',
              }),
            );
          case ('PUT', '/storage'):
            upload = bytes;
            uploadContentType = request.headers.value('content-type');
          case ('POST', '/api/v1/analyses/job/confirm'):
            confirmLength = bytes.length;
          case ('GET', '/api/v1/analyses/job'):
            statuses.moveNext();
            statusRequests++;
            response.write(
              jsonEncode({
                'status': statuses.current,
                if (statusRequests == 3)
                  'resultJson': jsonEncode({
                    'repetitionCount': 3,
                    'repetitions': [
                      {'startMs': 1000, 'bottomMs': 2250, 'endMs': 3000},
                    ],
                  }),
                if (statusRequests == 4) ...{
                  'repetitionCount': 2,
                  'repetitions': [
                    {'startMs': 1000, 'bottomMs': 1500, 'endMs': 2000},
                    {'startMs': 2500, 'bottomMs': 3000, 'endMs': 3500},
                  ],
                },
                'error': statuses.current == 'FAILED'
                    ? 'Человек вне кадра'
                    : null,
              }),
            );
          default:
            response.statusCode = 404;
        }
        await response.close();
      });

      final api = AnalysisApiService(baseUri);
      final request = AnalysisRequest(
        videoPath: file.path,
        exercise: 'squat',
        view: 'side',
        trackedSide: 'RIGHT',
      );
      final id = await api.submitAnalysis(request);
      expect(id, 'job');
      expect(calls, [
        'POST /api/v1/analyses',
        'PUT /storage?signature=a%2Bb',
        'POST /api/v1/analyses/job/confirm',
      ]);
      expect(creation, {
        'exercise': 'SQUAT',
        'view': 'SIDE',
        'trackedSide': 'RIGHT',
        'videoKey': matches(r'^videos/[0-9a-f]{32}\.mov$'),
      });
      expect(upload, [0, 1, 255]);
      expect(uploadContentType, isNull);
      expect(confirmLength, 0);

      expect((await api.checkStatus(id, request))['status'], 'queued');
      expect((await api.checkStatus(id, request))['status'], 'processing');
      final done = await api.checkStatus(id, request);
      expect(done['status'], 'completed');
      final result = AnalysisResult.fromJson(done['result']);
      expect(result.repetitionCount, 3);
      expect(result.repetitions.single.bottomSec, 2.25);
      expect(result.hasTechniqueFeedback, isFalse);
      final flatDone = await api.checkStatus(id, request);
      expect(flatDone['status'], 'completed');
      final flatResult = AnalysisResult.fromJson(flatDone['result']);
      expect(flatResult.repetitionCount, 2);
      expect(flatResult.repetitions.map((rep) => rep.bottomSec), [1.5, 3.0]);
      expect(await api.checkStatus(id, request), {
        'status': 'failed',
        'error': 'Человек вне кадра',
      });
      expect(ngrokHeaders, List.filled(calls.length, 'true'));
    },
  );
}
