import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:file_picker/file_picker.dart';
import 'models.dart';
import 'mock_api_service.dart';
import 'camera_screen.dart';
import 'app_theme.dart';
import 'analysis_api_service.dart';

void main() {
  runApp(const FitVisionApp(showSplash: true));
}

class FitVisionApp extends StatelessWidget {
  const FitVisionApp({super.key, this.showSplash = false});

  final bool showSplash;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'FitVision',
      debugShowCheckedModeBanner: false,
      theme: FitVisionTheme.dark,
      home: showSplash ? const _LaunchScreen() : const HomeScreen(),
    );
  }
}

class _LaunchScreen extends StatefulWidget {
  const _LaunchScreen();

  @override
  State<_LaunchScreen> createState() => _LaunchScreenState();
}

class _LaunchScreenState extends State<_LaunchScreen> {
  static const _background = AssetImage('assets/fitvision_splash.png');
  Timer? _timer;
  bool _loadingStarted = false;
  bool _showTitle = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_loadingStarted) return;
    _loadingStarted = true;
    unawaited(_playIntro());
  }

  Future<void> _playIntro() async {
    await precacheImage(_background, context, onError: (_, _) {});
    if (!mounted) return;
    setState(() => _showTitle = true);
    _timer = Timer(const Duration(seconds: 2), () {
      Navigator.of(context).pushReplacement(
        PageRouteBuilder<void>(
          transitionDuration: const Duration(milliseconds: 650),
          pageBuilder: (_, _, _) => const HomeScreen(),
          transitionsBuilder: (_, animation, _, child) => FadeTransition(
            opacity: animation.drive(CurveTween(curve: Curves.easeOut)),
            child: child,
          ),
        ),
      );
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    const lime = Color(0xFFD4FA53);
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle.light,
      child: Scaffold(
        backgroundColor: const Color(0xFF0B0C0A),
        body: Stack(
          fit: StackFit.expand,
          children: [
            Image(
              image: _background,
              fit: BoxFit.cover,
              excludeFromSemantics: true,
              errorBuilder: (_, _, _) => const SizedBox.expand(),
            ),
            SafeArea(
              minimum: const EdgeInsets.fromLTRB(28, 28, 28, 40),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(12),
                    child: Image.asset(
                      'assets/fitvision_mark.png',
                      width: 50,
                      height: 50,
                      excludeFromSemantics: true,
                    ),
                  ),
                  const Spacer(),
                  TweenAnimationBuilder<double>(
                    tween: Tween(begin: 0, end: _showTitle ? 1 : 0),
                    duration: const Duration(milliseconds: 850),
                    curve: Curves.easeOutCubic,
                    builder: (_, value, child) => Opacity(
                      opacity: value,
                      child: Transform.translate(
                        offset: Offset(0, 14 * (1 - value)),
                        child: child,
                      ),
                    ),
                    child: const Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        FittedBox(
                          fit: BoxFit.scaleDown,
                          alignment: Alignment.centerLeft,
                          child: Text.rich(
                            TextSpan(
                              text: 'Fit',
                              children: [
                                TextSpan(
                                  text: 'Vision',
                                  style: TextStyle(color: lime),
                                ),
                              ],
                            ),
                            maxLines: 1,
                            style: TextStyle(
                              color: Color(0xFFF7F8F1),
                              fontSize: 80,
                              fontWeight: FontWeight.w900,
                              letterSpacing: -5,
                              height: 0.98,
                            ),
                          ),
                        ),
                        SizedBox(height: 12),
                        Text(
                          'Анализ техники движений',
                          style: TextStyle(
                            color: Color(0xFFB8BBAF),
                            fontSize: 15,
                            letterSpacing: 0.2,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  static const _backendUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'https://onstage-outgrow-ferocious.ngrok-free.dev',
  );
  final AnalysisApiService? _api = _backendUrl.isEmpty
      ? null
      : AnalysisApiService(Uri.parse(_backendUrl));
  String selectedView = 'front';
  String? trackedSide;
  String? selectedFilePath;
  String? selectedFileName;
  bool isUploading = false;
  bool isPickingFile = false; // Флаг загрузки при выборе файла

  Future<void> recordVideo() async {
    setState(() => isPickingFile = true);
    try {
      final video = await Navigator.of(context).push<RecordedVideo>(
        MaterialPageRoute(builder: (_) => const CameraScreen()),
      );
      if (!mounted || video == null) return;
      setState(() {
        selectedFilePath = video.path;
        selectedFileName = video.name;
      });
    } finally {
      if (mounted) setState(() => isPickingFile = false);
    }
  }

  // Выбор видеофайла из памяти устройства с проверкой формата и размера
  Future<void> pickVideo() async {
    setState(() {
      isPickingFile = true;
    });

    try {
      FilePickerResult? result = await FilePicker.platform.pickFiles(
        type: FileType.video,
      );

      if (!mounted) return;

      if (result != null && result.files.single.path != null) {
        final file = result.files.single;
        final fileName = file.name.toLowerCase();

        // 1. Проверка формата (расширения)
        bool isValidExtension =
            fileName.endsWith('.mp4') ||
            fileName.endsWith('.mov') ||
            fileName.endsWith('.avi');
        if (!isValidExtension) {
          _showErrorSnackBar(
            "Неверный формат! Поддерживаются только .mp4, .mov, .avi",
          );
          return;
        }

        // 2. Проверка размера файла (до 100 МБ)
        if (file.size > 100 * 1024 * 1024) {
          _showErrorSnackBar(
            "Файл слишком большой! Максимальный размер 100 МБ",
          );
          return;
        }

        setState(() {
          selectedFilePath = file.path;
          selectedFileName = file.name;
        });
      }
    } catch (e) {
      if (mounted) _showErrorSnackBar("Ошибка при выборе файла");
    } finally {
      if (mounted) setState(() => isPickingFile = false);
    }
  }

  void _showErrorSnackBar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: Theme.of(context).colorScheme.errorContainer,
      ),
    );
  }

  // Запуск процесса анализа
  Future<void> startAnalysis() async {
    if (selectedFilePath == null) {
      _showErrorSnackBar("Пожалуйста, выберите видео файл");
      return;
    }
    final api = _api;
    if (api != null && trackedSide == null) {
      _showErrorSnackBar('Выберите левую или правую ногу для анализа.');
      return;
    }

    setState(() {
      isUploading = true; // блокируем повторное нажатие кнопки
    });

    final request = AnalysisRequest(
      videoPath: selectedFilePath!,
      videoName: selectedFileName,
      trackedSide: trackedSide,
      exercise: 'squat',
      view: selectedView,
    );

    try {
      final analysisId = await (api == null
          ? MockApiService.submitAnalysis(request)
          : api.submitAnalysis(request));
      if (!mounted) return;
      final rerecord = await Navigator.push<bool>(
        context,
        MaterialPageRoute(
          builder: (context) => WaitingScreen(
            analysisId: analysisId,
            loadStatus: api == null
                ? MockApiService.checkStatus
                : (id, _) => api.checkStatus(id, request),
          ),
        ),
      );
      if (mounted && rerecord == true) await recordVideo();
    } catch (_) {
      if (mounted) {
        _showErrorSnackBar('Не удалось запустить анализ. Попробуйте ещё раз.');
      }
    } finally {
      if (mounted) setState(() => isUploading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('FitVision'), centerTitle: true),
      body: Padding(
        padding: const EdgeInsets.all(24.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const SizedBox(height: 12),

            // Выбор ракурса съемки
            const Text(
              'Ракурс съемки:',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
            ),
            RadioGroup<String>(
              groupValue: selectedView,
              onChanged: (value) {
                if (value != null) setState(() => selectedView = value);
              },
              child: Row(
                children: [
                  Expanded(
                    child: RadioListTile<String>(
                      title: const Text('Спереди'),
                      value: 'front',
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: RadioListTile<String>(
                      title: const Text('Сбоку'),
                      value: 'side',
                    ),
                  ),
                ],
              ),
            ),
            if (_api != null)
              DropdownButtonFormField<String>(
                initialValue: trackedSide,
                decoration: const InputDecoration(
                  labelText: 'Нога для анализа',
                ),
                items: const [
                  DropdownMenuItem(value: 'LEFT', child: Text('Левая')),
                  DropdownMenuItem(value: 'RIGHT', child: Text('Правая')),
                ],
                onChanged: isUploading
                    ? null
                    : (value) => setState(() => trackedSide = value),
              ),
            const SizedBox(height: 20),

            FilledButton.icon(
              onPressed: (isUploading || isPickingFile) ? null : recordVideo,
              icon: const Icon(Icons.videocam),
              label: const Text('Записать видео'),
            ),
            const SizedBox(height: 12),

            // Кнопка загрузки видео с индикатором выбора
            ElevatedButton.icon(
              style: ElevatedButton.styleFrom(
                padding: const EdgeInsets.symmetric(vertical: 16),
              ),
              onPressed: (isUploading || isPickingFile) ? null : pickVideo,
              icon: isPickingFile
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.upload_file),
              label: Text(
                isPickingFile
                    ? 'Загрузка файла...'
                    : (selectedFileName == null
                          ? 'Выбрать видео'
                          : 'Изменить видео'),
              ),
            ),
            if (selectedFileName != null)
              Padding(
                padding: const EdgeInsets.only(top: 8.0),
                child: Text(
                  'Выбран файл: $selectedFileName',
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontSize: 12,
                    color: FitVisionTheme.muted,
                  ),
                ),
              ),

            const Spacer(),

            // Кнопка запуска анализа
            ElevatedButton(
              style: ElevatedButton.styleFrom(
                padding: const EdgeInsets.symmetric(vertical: 16),
                backgroundColor: FitVisionTheme.accent,
                foregroundColor: FitVisionTheme.background,
              ),
              onPressed: (isUploading || isPickingFile) ? null : startAnalysis,
              child: isUploading
                  ? const CircularProgressIndicator(
                      color: FitVisionTheme.background,
                    )
                  : const Text(
                      'Проверить технику',
                      style: TextStyle(fontSize: 18),
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

// Экран ожидания результатов анализа
class WaitingScreen extends StatefulWidget {
  final String analysisId;
  final Future<Map<String, dynamic>> Function(String, int) loadStatus;
  const WaitingScreen({
    super.key,
    required this.analysisId,
    this.loadStatus = MockApiService.checkStatus,
  });

  @override
  State<WaitingScreen> createState() => _WaitingScreenState();
}

class _WaitingScreenState extends State<WaitingScreen> {
  Timer? _timer;
  int _pollCount = 0;
  bool _polling = false;
  String _statusText = 'Готовим видео к обработке...';
  String? _failure;

  @override
  void initState() {
    super.initState();
    _startPolling();
  }

  void _startPolling() {
    _timer = Timer.periodic(const Duration(seconds: 4), (timer) async {
      if (_polling || !mounted) return;
      _polling = true;
      _pollCount++;

      try {
        final response = await widget.loadStatus(widget.analysisId, _pollCount);
        if (!mounted) return;
        final status = response['status'];

        setState(() {
          if (status == 'queued') _statusText = "Готовим видео к обработке...";
          if (status == 'processing') {
            _statusText = "Анализируем вашу технику...";
          }
        });

        if (status == 'completed') {
          final result = AnalysisResult.fromJson(response['result']);
          _timer?.cancel();

          if (!mounted) return;
          Navigator.pushReplacement(
            context,
            MaterialPageRoute(
              builder: (context) => ResultScreen(result: result),
            ),
          );
        } else if (status == 'failed') {
          _timer?.cancel();
          final message = response['error'];
          setState(() {
            _failure = message is String && message.trim().isNotEmpty
                ? message
                : 'Не удалось проанализировать видео.';
          });
        }
      } catch (e) {
        if (!mounted) return;
        setState(() {
          _statusText = "Проверяем подключение...";
        });
      } finally {
        _polling = false;
      }
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Анализ выполнения')),
      body: _failure != null
          ? Center(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(24),
                child: Column(
                  children: [
                    Text(_failure!, textAlign: TextAlign.center),
                    const SizedBox(height: 16),
                    FilledButton(
                      onPressed: () => Navigator.pop(context, true),
                      child: const Text('Перезаписать видео'),
                    ),
                  ],
                ),
              ),
            )
          : Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const CircularProgressIndicator(),
                  const SizedBox(height: 24),
                  Text(
                    _statusText,
                    style: const TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'Это займет несколько секунд',
                    style: TextStyle(color: FitVisionTheme.muted),
                  ),
                ],
              ),
            ),
    );
  }
}

// Экран результатов проверки
class ResultScreen extends StatelessWidget {
  final AnalysisResult result;

  const ResultScreen({super.key, required this.result});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Результаты')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (result.assessment == 'not_assessable')
              Card(
                color: Theme.of(context).colorScheme.errorContainer,
                child: Padding(
                  padding: const EdgeInsets.all(16.0),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.error_outline,
                        color: FitVisionTheme.danger,
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          'Не удалось оценить видео. Попробуйте записать под другим углом или при лучшем освещении',
                          style: const TextStyle(
                            fontSize: 15,
                            color: FitVisionTheme.danger,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              )
            else ...[
              Text(
                'Упражнение: ${result.exercise == "squat" ? "Приседания" : result.exercise}',
                style: const TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                ),
              ),
              Text('Ракурс: ${result.view == "front" ? "Спереди" : "Сбоку"}'),
              const Divider(height: 30),
              const Text(
                'Повторения:',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
              ),
              if (result.repetitionCount case final count?)
                Text('Всего повторений: $count'),
              const SizedBox(height: 10),
              ListView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: result.repetitions.length,
                itemBuilder: (context, index) {
                  final rep = result.repetitions[index];
                  return Card(
                    child: Padding(
                      padding: const EdgeInsets.all(12.0),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Повторение №${rep.index} (${rep.startSec}с – ${rep.endSec}с)',
                            style: const TextStyle(fontWeight: FontWeight.bold),
                          ),
                          const SizedBox(height: 6),
                          if (rep.bottomSec case final bottom?)
                            Text('Нижняя точка: $bottomс'),
                          if (rep.assessment != 'completed')
                            Text(
                              rep.assessment == 'not_assessable'
                                  ? 'Не удалось оценить это повторение. Попробуйте записать его заново.'
                                  : 'Повторение оценено не полностью. Данных недостаточно для полного вывода.',
                              style: const TextStyle(
                                color: FitVisionTheme.muted,
                              ),
                            ),
                          if (result.hasTechniqueFeedback &&
                              rep.assessment == 'completed' &&
                              rep.detectedErrors.isEmpty)
                            const Text(
                              '✅ Ошибки не обнаружены, продолжайте в том же духе!',
                              style: TextStyle(color: FitVisionTheme.accent),
                            ),
                          if (rep.detectedErrors.isNotEmpty)
                            Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: rep.detectedErrors.map((err) {
                                return Padding(
                                  padding: const EdgeInsets.only(top: 4.0),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        '❌ ${err.message}',
                                        style: const TextStyle(
                                          color: FitVisionTheme.danger,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),
                                      const SizedBox(height: 2),
                                      Text('💡 Совет: ${err.recommendation}'),
                                    ],
                                  ),
                                );
                              }).toList(),
                            ),
                        ],
                      ),
                    ),
                  );
                },
              ),
            ],
            const SizedBox(height: 20),
            ElevatedButton(
              style: ElevatedButton.styleFrom(
                minimumSize: const Size.fromHeight(48),
              ),
              onPressed: () =>
                  Navigator.popUntil(context, (route) => route.isFirst),
              child: const Text('Проверить другое видео'),
            ),
          ],
        ),
      ),
    );
  }
}
