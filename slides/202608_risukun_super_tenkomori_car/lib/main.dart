import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_deck/flutter_deck.dart';
import 'package:flutter_deck_storybook/flutter_deck_storybook.dart';
import 'package:flutter_deck_web_client/flutter_deck_web_client.dart';

import 'artwork_lettering.dart';
import 'speaker_notes.dart';

const _noHeader = FlutterDeckHeaderConfiguration(showHeader: false);
const _noFooter = FlutterDeckFooterConfiguration(showFooter: false);
const _forestGreen = Color(0xFF31533E);
const _paper = Color(0xFFFFFDF5);
const _comparisonAsset =
    'assets/risukun_super_tenkomori_car/09_yagni_comparison.png';
const _endingAsset = 'assets/risukun_super_tenkomori_car/10_ending.png';
const _aiTakeaway = 'すぐ作れる時代も、YAGNIに立ち返る';
const _talkText = TextStyle(
  fontFamily: 'Kiwi Maru',
  fontWeight: FontWeight.w500,
  color: _forestGreen,
  height: 1.2,
);

/// Routes remain stable when a new illustration is inserted into the story.
const risukunPages = <RisukunPageData>[
  RisukunPageData(
    route: '/01-title',
    title: 'タイトル',
    assetPath: 'assets/risukun_super_tenkomori_car/01_title.png',
    artworkSemanticLabel: 'リスくんのスーパーてんこもりカー',
    speakerNotes: SpeakerNotes.page01,
    sketchOrigin: Alignment(0.16, 0),
  ),
  RisukunPageData(
    route: '/01a-race-announcement',
    title: '森のレース大会を知る',
    assetPath: 'assets/risukun_super_tenkomori_car/01a_race_announcement.png',
    speakerNotes: SpeakerNotes.raceAnnouncement,
    sketchOrigin: Alignment(-0.40, 0.10),
    lettering: ArtworkLettering.raceSign,
  ),
  RisukunPageData(
    route: '/02-race-dream',
    title: 'レースの夢',
    assetPath: 'assets/risukun_super_tenkomori_car/02_race_dream.png',
    speakerNotes: SpeakerNotes.page02,
    sketchOrigin: Alignment(0.44, 0),
  ),
  RisukunPageData(
    route: '/03-building',
    title: '車をつくる',
    assetPath: 'assets/risukun_super_tenkomori_car/03_building.png',
    speakerNotes: SpeakerNotes.page03,
    sketchOrigin: Alignment(0.03, -0.08),
  ),
  RisukunPageData(
    route: '/04-super-tenkomori-car',
    title: 'てんこもりカー完成',
    assetPath: 'assets/risukun_super_tenkomori_car/04_super_tenkomori_car.png',
    speakerNotes: SpeakerNotes.page04,
    sketchOrigin: Alignment(0.15, 0.1),
  ),
  RisukunPageData(
    route: '/05-race-breakdown',
    title: 'レースで故障',
    assetPath: 'assets/risukun_super_tenkomori_car/05_race_breakdown.png',
    speakerNotes: SpeakerNotes.page05,
    sketchOrigin: Alignment(-0.14, 0.18),
  ),
  RisukunPageData(
    route: '/06-owl-doctor',
    title: 'フクロウ博士',
    assetPath: 'assets/risukun_super_tenkomori_car/06_owl_doctor.png',
    speakerNotes: SpeakerNotes.page06,
    sketchOrigin: Alignment(0.11, 0.03),
  ),
  RisukunPageData(
    route: '/07-new-car',
    title: '新しい車',
    assetPath: 'assets/risukun_super_tenkomori_car/07_new_car.png',
    speakerNotes: SpeakerNotes.page07,
    sketchOrigin: Alignment(0.2, -0.31),
  ),
  RisukunPageData(
    route: '/08-goal',
    title: 'ゴール',
    assetPath: 'assets/risukun_super_tenkomori_car/08_goal.png',
    speakerNotes: SpeakerNotes.page08,
    sketchOrigin: Alignment(0.04, -0.33),
  ),
  RisukunPageData(
    route: '/10-ending',
    title: 'おしまい',
    assetPath: _endingAsset,
    speakerNotes: SpeakerNotes.page10,
    sketchOrigin: Alignment(-0.03, 0.01),
    lettering: ArtworkLettering.ending,
  ),
];

void main() => runApp(const RisukunSuperTenkomoriCarApp());

class RisukunSuperTenkomoriCarApp extends StatefulWidget {
  const RisukunSuperTenkomoriCarApp({super.key});

  @override
  State<RisukunSuperTenkomoriCarApp> createState() =>
      _RisukunSuperTenkomoriCarAppState();
}

class _RisukunSuperTenkomoriCarAppState
    extends State<RisukunSuperTenkomoriCarApp> {
  late final StorybookSoundEffects _soundEffects;
  late final FlutterDeckTransition _storybookTransition;
  late final FlutterDeckTransition _materialTransition;

  @override
  void initState() {
    super.initState();
    _soundEffects = StorybookSoundEffects();
    const firstBookPageSlideNumber = 2; // The front cover is slide 1.
    final lastBookPageSlideNumber =
        firstBookPageSlideNumber + risukunPages.length - 1;
    final transitionBuilder = StorybookPageTurnTransitionBuilder(
      usePerspective: true,
      enableInkReveal: true,
      enableBookOpening: true,
      enableBookClosing: true,
      openingTargetSlideNumber: firstBookPageSlideNumber,
      closingTargetSlideNumber: lastBookPageSlideNumber + 1,
      bookPageStartSlideNumber: firstBookPageSlideNumber,
      bookPageEndSlideNumber: lastBookPageSlideNumber,
      useMaterialTransitionForOrdinarySlides: true,
      // The shared boundary animation allows at most eight staggered sheets.
      bookPageCount: 8,
      soundEffects: _soundEffects,
    );
    _storybookTransition = FlutterDeckTransition.custom(
      duration: StorybookPageTurnTransitionBuilder.referenceTurnDuration,
      reverseDuration: StorybookPageTurnTransitionBuilder.referenceTurnDuration,
      transitionBuilder: transitionBuilder,
    );
    _materialTransition = FlutterDeckTransition.custom(
      duration: const Duration(milliseconds: 360),
      reverseDuration: const Duration(milliseconds: 300),
      transitionBuilder: transitionBuilder,
    );
  }

  @override
  void dispose() {
    unawaited(_soundEffects.dispose());
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return FlutterDeckApp(
      client: FlutterDeckWebClient(),
      themeMode: ThemeMode.light,
      configuration: FlutterDeckConfiguration(
        controls: const FlutterDeckControlsConfiguration(
          presenterToolbarVisible: true,
        ),
        showProgress: false,
        transition: _materialTransition,
      ),
      slides: [
        _buildFrontCoverSlide(),
        for (final (index, page) in risukunPages.indexed)
          _buildImageSlide(page, pageNumber: index + 1),
        _buildBackCoverSlide(),
        FlutterDeckSlide.custom(
          configuration: const FlutterDeckSlideConfiguration(
            route: '/after-story/yagni-principle',
            title: 'YAGNI原則',
            steps: 3,
            header: _noHeader,
            footer: _noFooter,
            speakerNotes: SpeakerNotes.yagniPrinciple,
          ),
          builder: (context) =>
              const _PresentationCanvas(child: _YagniPrinciple()),
        ),
        FlutterDeckSlide.blank(
          configuration: const FlutterDeckSlideConfiguration(
            route: '/09-yagni-comparison',
            title: 'YAGNI原則',
            header: _noHeader,
            footer: _noFooter,
            preloadImages: {_comparisonAsset},
            speakerNotes: SpeakerNotes.page09,
          ),
          builder: (context) => const _PresentationCanvas(
            child: _LetteredArtwork(
              assetPath: _comparisonAsset,
              lettering: ArtworkLettering.comparison,
            ),
          ),
        ),
        FlutterDeckSlide.custom(
          configuration: const FlutterDeckSlideConfiguration(
            route: '/after-story/ai-yagni',
            title: 'AI時代にYAGNIへ立ち返る',
            header: _noHeader,
            footer: _noFooter,
            speakerNotes: SpeakerNotes.aiYagni,
          ),
          builder: (context) => _PresentationCanvas(
            child: Center(
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 48),
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  child: Text(
                    _aiTakeaway,
                    maxLines: 1,
                    style: _talkText.copyWith(fontSize: 64),
                  ),
                ),
              ),
            ),
          ),
        ),
        FlutterDeckSlide.custom(
          configuration: const FlutterDeckSlideConfiguration(
            route: '/after-story/ending-art',
            title: 'エンディング',
            header: _noHeader,
            footer: _noFooter,
            preloadImages: {_endingAsset},
            speakerNotes: SpeakerNotes.endingArt,
          ),
          builder: (context) => const _PresentationCanvas(
            child: _LetteredArtwork(
              assetPath: _endingAsset,
              lettering: ArtworkLettering.closing,
            ),
          ),
        ),
      ],
    );
  }

  FlutterDeckSlide _buildFrontCoverSlide() {
    return FlutterDeckSlide.blank(
      configuration: FlutterDeckSlideConfiguration(
        transition: _storybookTransition,
        route: '/front-cover',
        initial: true,
        title: '前カバー',
        header: _noHeader,
        footer: _noFooter,
        speakerNotes: SpeakerNotes.frontCover,
      ),
      builder: (context) => const StorybookBookCover(
        coverColor: _forestGreen,
        accentColor: Color(0xFFE7C978),
        child: SizedBox.shrink(),
      ),
    );
  }

  FlutterDeckSlide _buildImageSlide(
    RisukunPageData page, {
    required int pageNumber,
  }) {
    return FlutterDeckSlide.blank(
      configuration: FlutterDeckSlideConfiguration(
        transition: _storybookTransition,
        route: page.route,
        title: page.title,
        header: _noHeader,
        footer: _noFooter,
        preloadImages: {page.assetPath},
        speakerNotes: page.speakerNotes,
      ),
      builder: (context) => StorybookPage(
        key: ValueKey('risukun-page-$pageNumber'),
        pageNumber: pageNumber,
        designSize: artworkCanvas,
        totalPages: risukunPages.length,
        paperColor: _paper,
        coverColor: const Color(0xFF75523E),
        accentColor: const Color(0xFFB97840),
        outerPadding: EdgeInsets.zero,
        contentPadding: EdgeInsets.zero,
        borderRadius: 0,
        showPageNumber: false,
        circularSketchReveal: page.circularSketchReveal,
        child: _LetteredArtwork(
          assetPath: page.assetPath,
          imageKey: ValueKey('risukun-page-image-$pageNumber'),
          semanticLabel: page.artworkSemanticLabel,
          lettering: page.lettering,
        ),
      ),
    );
  }

  FlutterDeckSlide _buildBackCoverSlide() {
    return FlutterDeckSlide.blank(
      configuration: FlutterDeckSlideConfiguration(
        transition: _storybookTransition,
        route: '/back-cover',
        title: '裏表紙',
        speakerNotes: SpeakerNotes.backCover,
        header: _noHeader,
        footer: _noFooter,
      ),
      builder: (context) => const StorybookBookCover(
        backCover: true,
        coverColor: _forestGreen,
        accentColor: Color(0xFFE7C978),
        child: SizedBox.shrink(),
      ),
    );
  }
}

class _LetteredArtwork extends StatelessWidget {
  const _LetteredArtwork({
    required this.assetPath,
    required this.lettering,
    this.imageKey,
    this.semanticLabel,
  });

  final String assetPath;
  final List<Widget> lettering;
  final Key? imageKey;
  final String? semanticLabel;

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        Image.asset(
          assetPath,
          key: imageKey,
          semanticLabel: semanticLabel,
          fit: BoxFit.cover,
          filterQuality: FilterQuality.high,
        ),
        ...lettering,
      ],
    );
  }
}

class _PresentationCanvas extends StatelessWidget {
  const _PresentationCanvas({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => ColoredBox(
    color: _paper,
    child: SizedBox.expand(
      child: FittedBox(
        child: SizedBox.fromSize(size: artworkCanvas, child: child),
      ),
    ),
  );
}

class _YagniPrinciple extends StatelessWidget {
  const _YagniPrinciple();

  @override
  Widget build(BuildContext context) {
    return FlutterDeckSlideStepsBuilder(
      builder: (context, step) => Stack(
        alignment: Alignment.center,
        children: [
          _StepFade(
            visible: step >= 2,
            child: Text('YAGNI', style: _talkText.copyWith(fontSize: 156)),
          ),
          Positioned(
            top: artworkCanvas.height / 2 + 110,
            child: _StepFade(
              visible: step >= 3,
              child: Column(
                children: [
                  Text(
                    'You Aren’t Gonna Need It',
                    style: _talkText.copyWith(fontSize: 44),
                  ),
                  const SizedBox(height: 12),
                  Text('必要になったときに作る', style: _talkText.copyWith(fontSize: 36)),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _StepFade extends StatelessWidget {
  const _StepFade({required this.visible, required this.child});

  final bool visible;
  final Widget child;

  @override
  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
    tween: Tween<double>(end: visible ? 1 : 0),
    duration: MediaQuery.disableAnimationsOf(context)
        ? Duration.zero
        : const Duration(milliseconds: 300),
    child: child,
    builder: (context, opacity, child) => opacity == 0
        ? const SizedBox.shrink()
        : Opacity(opacity: opacity, child: child),
  );
}

class RisukunPageData {
  const RisukunPageData({
    required this.route,
    required this.title,
    required this.assetPath,
    required this.speakerNotes,
    required this.sketchOrigin,
    this.artworkSemanticLabel,
    this.lettering = const [],
  });

  final String route;
  final String title;
  final String assetPath;
  final String speakerNotes;
  final Alignment sketchOrigin;
  final String? artworkSemanticLabel;
  final List<Widget> lettering;

  StorybookCircularSketchReveal get circularSketchReveal =>
      StorybookCircularSketchReveal(
        origin: sketchOrigin,
        artworkAspectRatio: artworkCanvas.aspectRatio,
      );
}
