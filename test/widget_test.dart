import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fitvision/main.dart';

void main() {
  testWidgets('Стартовая заставка открывает главный экран', (tester) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(393, 852);
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const MaterialApp(home: SizedBox()));
    final context = tester.element(find.byType(SizedBox).first);
    await tester.runAsync(() async {
      await precacheImage(
        const AssetImage('assets/fitvision_splash.png'),
        context,
      );
    });
    await tester.pumpWidget(const FitVisionApp(showSplash: true));
    await tester.pump(const Duration(milliseconds: 850));
    expect(find.text('Анализ техники движений'), findsOneWidget);
    expect(find.byType(HomeScreen), findsNothing);

    await tester.pump(const Duration(milliseconds: 1149));
    expect(find.byType(HomeScreen), findsNothing);
    await tester.pump(const Duration(milliseconds: 1));
    await tester.pumpAndSettle();
    expect(find.byType(HomeScreen), findsOneWidget);
    expect(find.text('Анализ техники движений'), findsNothing);

    final home = tester.element(find.byType(HomeScreen));
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump();
    expect(tester.element(find.byType(HomeScreen)), same(home));
    expect(find.text('Анализ техники движений'), findsNothing);
  });

  testWidgets('Главный экран показывает выбор видео и ракурс спереди', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(const FitVisionApp());

    expect(find.text('FitVision'), findsOneWidget);
    expect(find.text('Выбрать видео'), findsOneWidget);
    expect(find.text('Проверить технику'), findsOneWidget);
    expect(
      tester
          .widget<RadioGroup<String>>(find.byType(RadioGroup<String>))
          .groupValue,
      'front',
    );
  });

  testWidgets('Ракурс можно переключить на боковой и обратно', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(const FitVisionApp());

    for (final view in {'Сбоку': 'side', 'Спереди': 'front'}.entries) {
      await tester.tap(find.text(view.key));
      await tester.pump();

      expect(
        tester
            .widget<RadioGroup<String>>(find.byType(RadioGroup<String>))
            .groupValue,
        view.value,
      );
    }
  });

  testWidgets('Без видео анализ не запускается и появляется подсказка', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(const FitVisionApp());

    await tester.tap(find.text('Проверить технику'));
    await tester.pumpAndSettle();

    expect(find.text('Пожалуйста, выберите видео файл'), findsOneWidget);
    expect(find.byType(HomeScreen), findsOneWidget);
    expect(find.byType(WaitingScreen), findsNothing);
  });
}
