import 'package:flutter/material.dart';

const artworkCanvas = Size(1200, 675);

/// Label bounds are fractions of the illustration. StorybookPage scales the
/// finished composition, including its lettering, to the presentation window.
abstract final class ArtworkLettering {
  static const raceSign = [
    _ArtworkLabel(
      'もりの\nレース\nたいかい',
      bounds: Rect.fromLTWH(.465, .155, .435, .489),
      fontSize: 86,
      lineHeight: 1.13,
      halo: false,
    ),
  ];

  static const comparison = [
    _ArtworkLabel(
      'YAGNI（ヤグニ）げんそく：「いま いること」だけ！',
      bounds: Rect.fromLTWH(.02, .02, .96, .12),
      fontSize: 42,
    ),
    _ArtworkLabel(
      'あとでいいもの',
      bounds: Rect.fromLTWH(.04, .854, .44, .11),
      fontSize: 40,
    ),
    _ArtworkLabel(
      'いまいるもの',
      bounds: Rect.fromLTWH(.52, .854, .44, .11),
      fontSize: 40,
    ),
  ];

  static const ending = [
    _ArtworkLabel(
      'またね！',
      bounds: Rect.fromLTWH(.25, .78, .50, .13),
      fontSize: 53,
    ),
    _ArtworkLabel(
      'おわり',
      bounds: Rect.fromLTWH(.25, .886, .50, .09),
      fontSize: 34,
    ),
  ];

  static const closing = [
    _ArtworkLabel(
      'おしまい',
      bounds: Rect.fromLTWH(.25, .81, .50, .13),
      fontSize: 56,
    ),
  ];
}

class _ArtworkLabel extends StatelessWidget {
  const _ArtworkLabel(
    this.text, {
    required this.bounds,
    required this.fontSize,
    this.lineHeight = 1,
    this.halo = true,
  });

  final String text;
  final Rect bounds;
  final double fontSize;
  final double lineHeight;
  final bool halo;

  @override
  Widget build(BuildContext context) {
    return Positioned(
      left: bounds.left * artworkCanvas.width,
      top: bounds.top * artworkCanvas.height,
      width: bounds.width * artworkCanvas.width,
      height: bounds.height * artworkCanvas.height,
      child: FittedBox(
        fit: BoxFit.scaleDown,
        child: Text(
          text,
          textAlign: TextAlign.center,
          softWrap: false,
          textScaler: TextScaler.noScaling,
          style: TextStyle(
            fontFamily: 'Kiwi Maru',
            fontSize: fontSize,
            fontWeight: FontWeight.w500,
            height: lineHeight,
            color: const Color(0xFF3B2C20),
            shadows: halo
                ? const [
                    Shadow(color: Color(0xFFFFF9E7), blurRadius: 3),
                    Shadow(color: Color(0xFFFFF9E7), blurRadius: 3),
                  ]
                : null,
          ),
        ),
      ),
    );
  }
}
