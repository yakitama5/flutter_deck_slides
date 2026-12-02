import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_deck/flutter_deck.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_deck_storybook/flutter_deck_storybook.dart';
import 'package:flutter_deck_storybook/src/storybook_reveal.dart';
import 'package:risukun_super_tenkomori_car_202608/main.dart';
import 'package:risukun_super_tenkomori_car_202608/speaker_notes.dart';

void main() {
  test('the book ends with the story and the talk follows the back cover', () {
    expect(
      risukunPages.map((page) => page.route),
      orderedEquals([
        '/01-title',
        '/01a-race-announcement',
        '/02-race-dream',
        '/03-building',
        '/04-super-tenkomori-car',
        '/05-race-breakdown',
        '/06-owl-doctor',
        '/07-new-car',
        '/08-goal',
        '/10-ending',
      ]),
    );
    expect(
      risukunPages.map((page) => page.assetPath),
      orderedEquals(<String>[
        'assets/risukun_super_tenkomori_car/01_title.png',
        'assets/risukun_super_tenkomori_car/01a_race_announcement.png',
        'assets/risukun_super_tenkomori_car/02_race_dream.png',
        'assets/risukun_super_tenkomori_car/03_building.png',
        'assets/risukun_super_tenkomori_car/04_super_tenkomori_car.png',
        'assets/risukun_super_tenkomori_car/05_race_breakdown.png',
        'assets/risukun_super_tenkomori_car/06_owl_doctor.png',
        'assets/risukun_super_tenkomori_car/07_new_car.png',
        'assets/risukun_super_tenkomori_car/08_goal.png',
        'assets/risukun_super_tenkomori_car/10_ending.png',
      ]),
    );

    expect(
      SpeakerNotes.all,
      orderedEquals([
        SpeakerNotes.frontCover,
        ...risukunPages.map((page) => page.speakerNotes),
        SpeakerNotes.backCover,
        SpeakerNotes.yagniPrinciple,
        SpeakerNotes.page09,
        SpeakerNotes.aiYagni,
        SpeakerNotes.endingArt,
      ]),
    );
    expect(risukunPages[1].title, '森のレース大会を知る');
    expect(
      risukunPages[1].speakerNotes.trim(),
      '今日は 森のレース大会。\nリスくんは、誰よりも速い車を作ることに決めました。',
    );
    expect(risukunPages.first.speakerNotes, isNot(contains('今日は 森のレース大会。')));
    final notes = SpeakerNotes.all.join('\n');
    expect(notes, contains('それでは、発表を始めます。'));
    expect(notes, contains('『リスくんの スーパー・てんこもり・カー』'));
    expect(SpeakerNotes.page10, isNot(contains('YAGNI')));
    expect(SpeakerNotes.yagniPrinciple, contains('You Aren’t Gonna Need It'));
    expect(SpeakerNotes.aiYagni, contains('AI'));
    expect(notes, contains('ご清聴ありがとうございました。'));

    for (final page in risukunPages) {
      final reveal = page.circularSketchReveal;
      expect(reveal.origin.x, inInclusiveRange(-1, 1));
      expect(reveal.origin.y, inInclusiveRange(-1, 1));
      expect(reveal.artworkAspectRatio, 16 / 9);
      expect(reveal.initialRadiusFraction, inInclusiveRange(0, 1));
      expect(reveal.focusRadiusFraction, inExclusiveRange(0, 1.000001));
      expect(reveal.focusLineFraction, inExclusiveRange(0, 1.000001));
      expect(reveal.surroundingFadeFraction, inExclusiveRange(0, 1.000001));
      expect(reveal.softEdgeFraction, inExclusiveRange(0, 1.000001));
      expect(
        reveal.focusLineFraction + reveal.surroundingFadeFraction,
        lessThan(1),
      );
    }
  });

  testWidgets(
    'arrow keys turn ten story pages, fade in YAGNI and close on lettered art',
    (tester) async {
      Future<void> press(LogicalKeyboardKey key) async {
        await tester.sendKeyEvent(key);
        await tester.pumpAndSettle();
      }

      void expectPlainCover(String key) {
        final cover = find.byKey(ValueKey(key));
        expect(cover, findsOneWidget);
        expect(
          find.descendant(of: cover, matching: find.byType(Text)),
          findsNothing,
        );
        expect(
          find.descendant(of: cover, matching: find.byType(Icon)),
          findsNothing,
        );
      }

      final platform = tester.platformDispatcher;
      platform.platformBrightnessTestValue = Brightness.dark;
      addTearDown(platform.clearPlatformBrightnessTestValue);

      await tester.pumpWidget(const RisukunSuperTenkomoriCarApp());
      await tester.pumpAndSettle();

      expectPlainCover('storybook-book-front-cover');
      final cover = tester.element(find.byType(StorybookBookCover));
      expect(Theme.of(cover).brightness, Brightness.light);
      expect(find.byType(FlutterDeckProgressIndicator), findsNothing);

      for (
        var pageNumber = 1;
        pageNumber <= risukunPages.length;
        pageNumber++
      ) {
        await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
        await tester.pumpAndSettle();
        final pageImage = find.byKey(
          ValueKey('risukun-page-image-$pageNumber'),
        );
        expect(pageImage, findsOneWidget);
        final page = tester.widget<StorybookPage>(
          find.byKey(ValueKey('risukun-page-$pageNumber')),
        );
        final deck = tester.element(find.byType(StorybookPage)).flutterDeck;
        expect(deck.configuration.route, risukunPages[pageNumber - 1].route);
        expect(page.pageNumber, pageNumber);
        expect(page.totalPages, 10);
        const overlayText = {
          2: ['もりの\nレース\nたいかい'],
          10: ['またね！', 'おわり'],
        };
        final ink = find.byType(StorybookInkReveal);
        for (final label in overlayText[pageNumber] ?? <String>[]) {
          expect(
            find.descendant(of: ink, matching: find.text(label)),
            findsOneWidget,
          );
        }
        if (pageNumber == 1) {
          final image = tester.widget<Image>(pageImage);
          expect(
            image.image,
            const AssetImage('assets/risukun_super_tenkomori_car/01_title.png'),
          );
          expect(image.semanticLabel, 'リスくんのスーパーてんこもりカー');
          expect(find.text('りすくんの'), findsNothing);
          expect(find.text('スーパーてんこもりカー'), findsNothing);
          expect(find.text('さく　やくらん'), findsNothing);
        }
        if (pageNumber == 2) {
          for (final size in [const Size(1280, 720), const Size(600, 800)]) {
            await tester.binding.setSurfaceSize(size);
            await tester.pumpAndSettle();
            final art = tester.getRect(
              find.byKey(const ValueKey('risukun-page-image-2')),
            );
            final sign = tester.getRect(find.text('もりの\nレース\nたいかい'));
            final signBounds = Rect.fromLTWH(
              art.left + art.width * .465,
              art.top + art.height * .155,
              art.width * .435,
              art.height * .489,
            );
            expect(sign.center.dx, closeTo(signBounds.center.dx, .1));
            expect(sign.center.dy, closeTo(signBounds.center.dy, .1));
            expect(signBounds.contains(sign.topLeft), isTrue);
            expect(signBounds.inflate(.1).contains(sign.bottomRight), isTrue);
          }
          await tester.binding.setSurfaceSize(null);
          await tester.pumpAndSettle();
        }
        expect(find.byType(FlutterDeckProgressIndicator), findsNothing);
        expect(
          page.circularSketchReveal,
          risukunPages[pageNumber - 1].circularSketchReveal,
        );
      }

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pumpAndSettle();
      expectPlainCover('storybook-book-back-cover');
      expect(find.byType(FlutterDeckProgressIndicator), findsNothing);
      final backCover = tester
          .element(find.byType(StorybookBookCover))
          .flutterDeck;
      expect(backCover.configuration.route, '/back-cover');
      expect(backCover.configuration.speakerNotes, SpeakerNotes.backCover);

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 150));
      expect(
        find.byKey(const ValueKey('storybook-material-slide-transition')),
        findsWidgets,
      );
      expect(find.byType(StorybookInkReveal), findsNothing);
      await tester.pumpAndSettle();
      final steps = find.byType(FlutterDeckSlideStepsBuilder);
      final principle = tester.element(steps).flutterDeck;
      expect(principle.configuration.route, '/after-story/yagni-principle');
      expect(principle.configuration.title, 'YAGNI原則');
      expect(principle.configuration.steps, 3);
      expect(principle.configuration.speakerNotes, SpeakerNotes.yagniPrinciple);
      final slideText = find.descendant(
        of: find.byType(Scaffold).last,
        matching: find.byType(Text),
      );
      final acronym = find.text('YAGNI');
      final expansion = find.text('You Aren’t Gonna Need It');
      final meaning = find.text('必要になったときに作る');
      Opacity fadeFor(Finder label) => tester.widget<Opacity>(
        find.ancestor(
          of: label,
          matching: find.descendant(of: steps, matching: find.byType(Opacity)),
        ),
      );

      Future<void> pumpMidFade(LogicalKeyboardKey key) async {
        await tester.sendKeyEvent(key);
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 150));
      }

      expect(slideText, findsNothing);
      expect(find.byType(Image), findsNothing);
      await pumpMidFade(LogicalKeyboardKey.arrowRight);
      expect(fadeFor(acronym).opacity, inExclusiveRange(0, 1));
      expect(slideText, findsOneWidget);
      final titleCenter = tester.getCenter(acronym);
      expect((titleCenter - tester.getCenter(steps)).distance, lessThan(.01));
      await tester.pumpAndSettle();
      expect(fadeFor(acronym).opacity, 1);
      await pumpMidFade(LogicalKeyboardKey.arrowRight);
      final detailFade = fadeFor(expansion);
      expect(detailFade.opacity, inExclusiveRange(0, 1));
      expect(fadeFor(meaning), same(detailFade));
      expect(fadeFor(acronym).opacity, 1);
      expect(tester.getCenter(acronym), titleCenter);
      expect(
        tester.getTopLeft(expansion).dy,
        greaterThan(tester.getBottomLeft(acronym).dy),
      );
      expect(
        tester.getTopLeft(meaning).dy,
        greaterThan(tester.getBottomLeft(expansion).dy),
      );
      await tester.pumpAndSettle();
      expect(fadeFor(expansion).opacity, 1);
      await pumpMidFade(LogicalKeyboardKey.arrowLeft);
      expect(fadeFor(expansion).opacity, inExclusiveRange(0, 1));
      expect(fadeFor(acronym).opacity, 1);
      expect(tester.getCenter(acronym), titleCenter);
      await tester.pumpAndSettle();
      expect(acronym, findsOneWidget);
      expect(slideText, findsOneWidget);
      await pumpMidFade(LogicalKeyboardKey.arrowLeft);
      expect(fadeFor(acronym).opacity, inExclusiveRange(0, 1));
      await tester.pumpAndSettle();
      expect(slideText, findsNothing);
      await press(LogicalKeyboardKey.arrowRight);
      await press(LogicalKeyboardKey.arrowRight);
      await press(LogicalKeyboardKey.arrowRight);
      final heading = find.text('YAGNI（ヤグニ）げんそく：「いま いること」だけ！');
      expect(heading, findsOneWidget);
      expect(find.text('あとでいいもの'), findsOneWidget);
      expect(find.text('いまいるもの'), findsOneWidget);
      final comparison = tester.element(heading).flutterDeck;
      expect(comparison.configuration.route, '/09-yagni-comparison');
      expect(comparison.configuration.title, 'YAGNI原則');
      expect(comparison.configuration.speakerNotes, SpeakerNotes.page09);
      expect(
        find.image(
          const AssetImage(
            'assets/risukun_super_tenkomori_car/09_yagni_comparison.png',
          ),
        ),
        findsOneWidget,
      );
      expect(find.byType(StorybookPage), findsNothing);
      expect(find.byType(StorybookInkReveal), findsNothing);

      await press(LogicalKeyboardKey.arrowRight);
      expect(slideText, findsOneWidget);
      final takeaway = tester.widget<Text>(slideText);
      expect(takeaway.data, 'すぐ作れる時代も、YAGNIに立ち返る');
      expect(takeaway.maxLines, 1);
      final aiSlide = tester.element(slideText).flutterDeck;
      expect(aiSlide.configuration.route, '/after-story/ai-yagni');
      expect(aiSlide.configuration.speakerNotes, SpeakerNotes.aiYagni);
      expect(find.byType(StorybookPage), findsNothing);
      expect(find.byType(StorybookInkReveal), findsNothing);

      await tester.binding.setSurfaceSize(const Size(1600, 900));
      await tester.pumpAndSettle();
      await press(LogicalKeyboardKey.arrowRight);
      final endingArt = find.image(AssetImage(risukunPages.last.assetPath));
      expect(endingArt, findsOneWidget);
      expect(tester.getRect(endingArt), Offset.zero & const Size(1600, 900));
      final closingSlide = tester.element(endingArt).flutterDeck;
      expect(closingSlide.configuration.route, '/after-story/ending-art');
      expect(closingSlide.configuration.speakerNotes, SpeakerNotes.endingArt);
      expect(closingSlide.slideNumber, closingSlide.router.slides.length);
      final closingText = find.text('おしまい');
      expect(slideText, findsOneWidget);
      expect(closingText, findsOneWidget);
      expect(tester.widget<Text>(closingText).style?.fontFamily, 'Kiwi Maru');
      final closingTextCenter = tester.getCenter(closingText);
      expect(closingTextCenter.dx, closeTo(800, .1));
      expect(closingTextCenter.dy, inExclusiveRange(720, 900));
      expect(find.byType(StorybookBookCover), findsNothing);
      expect(find.byType(StorybookPage), findsNothing);
      expect(find.byType(StorybookInkReveal), findsNothing);
      await tester.binding.setSurfaceSize(null);
      await tester.pumpAndSettle();

      await press(LogicalKeyboardKey.arrowLeft);
      expect(find.text(takeaway.data!), findsOneWidget);
      await press(LogicalKeyboardKey.arrowLeft);
      expect(heading, findsOneWidget);
      await press(LogicalKeyboardKey.arrowLeft);
      expect(steps, findsOneWidget);
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 150));
      expect(
        find.byKey(const ValueKey('storybook-material-slide-transition')),
        findsWidgets,
      );
      expect(find.byType(StorybookInkReveal), findsNothing);
      await tester.pumpAndSettle();
      expect(
        find.byKey(const ValueKey('storybook-book-back-cover')),
        findsOneWidget,
      );
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 850));
      expect(
        find.byKey(const ValueKey('storybook-book-opening-reveal')),
        findsWidgets,
      );
      await tester.pumpAndSettle();
      expect(find.text('おわり'), findsOneWidget);
      expect(
        tester
            .element(find.byType(StorybookPage))
            .flutterDeck
            .configuration
            .route,
        '/10-ending',
      );
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'circular reveal remains stable on revisit and rapid navigation',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(1600, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      await tester.pumpWidget(const RisukunSuperTenkomoriCarApp());
      await tester.pumpAndSettle();

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pumpAndSettle();
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 850));
      expect(
        find.byKey(const ValueKey('storybook-page-turn-outgoing-sheet')),
        findsOneWidget,
      );
      await tester.pumpAndSettle();
      expect(
        find.byKey(const ValueKey('risukun-page-image-2')),
        findsOneWidget,
      );

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 850));
      expect(
        find.byKey(const ValueKey('storybook-page-cover-incoming-sheet')),
        findsOneWidget,
      );
      await tester.pumpAndSettle();
      expect(
        find.byKey(const ValueKey('risukun-page-image-1')),
        findsOneWidget,
      );

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump(const Duration(milliseconds: 350));
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
      await tester.pump(const Duration(milliseconds: 120));
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pumpAndSettle();

      expect(find.byType(StorybookPage), findsOneWidget);
      final visiblePage = tester.widget<StorybookPage>(
        find.byType(StorybookPage),
      );
      expect(visiblePage.circularSketchReveal, isNotNull);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('live route transition starts the reveal sequence', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1600, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(const RisukunSuperTenkomoriCarApp());
    await tester.pumpAndSettle();

    await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 1700));
    await tester.pump(const Duration(milliseconds: 800));
    await tester.pump(const Duration(milliseconds: 450));

    expect(find.byKey(const ValueKey('risukun-page-image-1')), findsOneWidget);

    final scopes = tester.widgetList<StorybookRevealScope>(
      find.byType(StorybookRevealScope),
    );
    expect(scopes, isNotEmpty);
    final progress = scopes
        .map(
          (scope) =>
              'ink=${scope.inkProgress}, sketch=${scope.sketchProgress}, '
              'paint=${scope.paintProgress}',
        )
        .join('; ');
    expect(scopes.any((scope) => scope.inkProgress != null), isTrue);
    expect(
      scopes.any(
        (scope) =>
            scope.inkProgress != null &&
            scope.inkProgress! > 0 &&
            scope.inkProgress! < 1,
      ),
      isTrue,
      reason: progress,
    );
    expect(
      scopes.any((scope) => scope.sketchProgress > 0),
      isTrue,
      reason: progress,
    );
    expect(scopes.any((scope) => scope.paintProgress < 1), isTrue);
  });

  testWidgets('book boundary transitions keep the existing tabletop owner', (
    tester,
  ) async {
    await tester.pumpWidget(const RisukunSuperTenkomoriCarApp());
    await tester.pumpAndSettle();

    await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
    await tester.pump();
    await tester.pump(Duration.zero);
    expect(find.byType(StorybookBookTabletop), findsOneWidget);
    expect(find.byType(Opacity), findsNothing);
    expect(
      find.byKey(const ValueKey('storybook-book-opening-cover-tabletop')),
      findsNothing,
    );
    await tester.pumpAndSettle();

    for (var pageNumber = 2; pageNumber <= risukunPages.length; pageNumber++) {
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pumpAndSettle();
    }

    await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
    await tester.pump();
    expect(
      find.byKey(const ValueKey('storybook-book-closing-underlay-tabletop')),
      findsOneWidget,
    );
    expect(find.byType(Opacity), findsNothing);
    await tester.pumpAndSettle();
    expect(
      find.byKey(const ValueKey('storybook-book-closing-cover-tabletop')),
      findsOneWidget,
    );
    expect(tester.takeException(), isNull);
  });
}
