// Screenshots for the website. Run in a scratch clone only:
//   flutter test integration_test/site_shots_test.dart -d linux \
//     --dart-define=LANG=en --dart-define=DEMO=<dir with .lauti files> \
//     --dart-define=OUT=<output dir> --dart-define=TMP=<scratch dir>
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:just_audio_media_kit/just_audio_media_kit.dart';
import 'package:lauti/datamodel/enums.dart';
import 'package:lauti/datamodel/lauti.dart';
import 'package:lauti/debug_locale.dart';
import 'package:lauti/export_import/lauti_importer.dart';
import 'package:lauti/extras_password.dart';
import 'package:lauti/kiosk_util.dart';
import 'package:lauti/l10n/app_localizations.dart';
import 'package:lauti/main.dart';
import 'package:lauti/navidrome/navidrome_service.dart';
import 'package:lauti/navidrome/subsonic_cover_cache.dart';
import 'package:lauti/onboarding/onboarding_service.dart';
import 'package:lauti/stats/stats_service.dart';
import 'package:lauti/storage/lauti_db.dart';
import 'package:lauti/theme_settings.dart';
import 'package:path_provider_platform_interface/path_provider_platform_interface.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../test/support/fakes.dart';

const lang = String.fromEnvironment('LANG', defaultValue: 'en');
const demoDir = String.fromEnvironment('DEMO');
const outDir = String.fromEnvironment('OUT');
const tmpDir = String.fromEnvironment('TMP');
const only = String.fromEnvironment('ONLY'); // comma list of shot names
/// Demo content exists in en and de; other UI languages use the English sets.
const demoLang = lang == 'de' ? 'de' : 'en';

/// Phone portrait, 19.5:9 (Pixel-like). Every shot must have exactly this size.
const shotWidth = 1080, shotHeight = 2340;
const dpr = 2.625;

class _Paths extends PathProviderPlatform {
  String _d(String n) {
    final d = Directory('$tmpDir/$n')..createSync(recursive: true);
    return d.path;
  }

  @override
  Future<String?> getApplicationDocumentsPath() async => _d('docs');
  @override
  Future<String?> getApplicationSupportPath() async => _d('support');
  @override
  Future<String?> getTemporaryPath() async => _d('tmp');
  @override
  Future<String?> getApplicationCachePath() async => _d('cache');
}

final _boundary = GlobalKey();
final taken = <String>[];

Future<void> settle(WidgetTester t, [int ms = 1200]) async {
  for (var i = 0; i < ms ~/ 100; i++) {
    await t.pump(const Duration(milliseconds: 100));
  }
}

Future<void> shot(WidgetTester t, String name) async {
  await settle(t);
  if (only.isNotEmpty && !only.split(',').contains(name)) return;
  final ro =
      _boundary.currentContext!.findRenderObject() as RenderRepaintBoundary;
  final img = await ro.toImage(pixelRatio: dpr);
  final w = img.width, h = img.height;
  if ((w - shotWidth).abs() > 1 || (h - shotHeight).abs() > 1) {
    fail('$name is ${w}x$h, expected ${shotWidth}x$shotHeight (portrait phone)');
  }
  final bytes = await img.toByteData(format: ui.ImageByteFormat.png);
  final f = File('$outDir/$lang/$name.png')..createSync(recursive: true);
  f.writeAsBytesSync(bytes!.buffer.asUint8List());
  taken.add(name);
  // ignore: avoid_print
  print('SHOT $name ${w}x$h');
}

Future<void> tapText(WidgetTester t, String text, {int ms = 1200}) async {
  final f = find.text(text);
  expect(f, findsWidgets, reason: 'no widget with text "$text"');
  await t.tap(f.last, warnIfMissed: false);
  await settle(t, ms);
}

/// Pops the topmost route (sheet, dialog or page) of the root navigator.
Future<void> popTop(WidgetTester t) async {
  t.state<NavigatorState>(find.byType(Navigator).first).maybePop();
  await settle(t, 1000);
}

Future<void> closeSheet(WidgetTester t) => popTop(t);

/// Runs [step]; a failing step is logged and skipped so the other shots
/// still get taken.
Future<void> step(WidgetTester t, String name, Future<void> Function() body,
    List<String> failed) async {
  try {
    await body();
  } catch (e, st) {
    failed.add(name);
    // ignore: avoid_print
    print('STEP FAILED $name: $e\n$st');
  }
}

void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  binding.framePolicy = LiveTestWidgetsFlutterBindingFramePolicy.fullyLive;

  testWidgets('site screenshots ($lang)', (t) async {
    t.view.physicalSize = const Size(shotWidth * 1.0, shotHeight * 1.0);
    t.view.devicePixelRatio = dpr;
    JustAudioMediaKit.ensureInitialized();
    PathProviderPlatform.instance = _Paths();
    SharedPreferences.setMockInitialValues({
      // Own lock set and tour done, so no hint texts in the shots
      // (except cards-empty, which shows the first-run hint on purpose).
      'password': ['2', '0', '3', '1'],
      'onboarding_kids_mode_started': true,
      'onboarding_kids_mode_completed': true,
    });
    DebugLocale.locale.value = Locale(lang);
    final l = lookupAppLocalizations(Locale(lang));
    final nfc = FakeNfc();
    NfcFactory.setInstance(nfc);

    await LautiDb.initialize();
    final sets = {
      'bedtime': demoLang == 'de' ? 'Gute Nacht' : 'Bedtime',
      'car-trips': demoLang == 'de' ? 'Autofahrt' : 'Car trips',
      'big-kids': demoLang == 'de' ? 'Große Kinder' : 'Big kids',
    };
    for (final e in sets.entries) {
      await LautiImporter.importSet('$demoDir/$demoLang/${e.key}.lauti', e.value);
      // The importer derives ids from the clock; keep sets apart.
      await Future<void>.delayed(const Duration(milliseconds: 1100));
    }
    // Extract embedded covers one at a time: parallel extraction of the
    // same cover races in SubsonicCoverCache.storeLocalCover (app bug).
    for (final f in Directory('$tmpDir/docs/audio').listSync()) {
      await SubsonicCoverCache.instance.extractLocalCover(f.path);
    }
    final lauti = Lauti();
    await lauti.initialize();
    await PasswordService.initialize();
    await KioskModeSettings.initialize();
    await ThemeSettings.initialize();
    await NavidromeService.instance.load();
    await StatsService.instance.initialize();
    await OnboardingService.instance.initialize();
    await startCouplingForShots(lauti);

    await t.pumpWidget(
        RepaintBoundary(key: _boundary, child: LautiApp(lauti: lauti)));
    await settle(t, 2500);
    final failed = <String>[];

    Future<void> openDrawerItem(String label) async {
      await t.tap(find.byIcon(Icons.menu).first);
      await settle(t, 800);
      await tapText(t, label);
    }

    Future<void> openSet(String key) async {
      await openDrawerItem(l.sets);
      await tapText(t, sets[key]!, ms: 4000);
    }

    Future<void> back() => popTop(t);

    Future<void> leaveKidsMode() async {
      lauti.setMode(LautiMode.parent);
      await lauti.audio.stop();
      await settle(t, 1000);
    }

    // 1. Front page flow: empty Cards tab (onboarding hint).
    await step(t, 'cards-empty', () => shot(t, 'cards-empty'), failed);

    // 2. Sets overview.
    await step(t, 'sets', () async {
      await openDrawerItem(l.sets);
      await settle(t, 2500);
      await shot(t, 'sets');
    }, failed);

    // 3. Bedtime set: card list, then a playlist, then the Add sheet.
    await step(t, 'set-bedtime', () async {
      await openSet('bedtime');
      await shot(t, 'set-bedtime');
    }, failed);
    await step(t, 'playlist', () async {
      await tapText(t, demoLang == 'de' ? 'Mondbär-Schlaflieder' : 'Moon Bear Lullabies',
          ms: 3000);
      await shot(t, 'playlist');
      await t.tap(find.text(l.buttonAdd).last);
      await settle(t, 1500);
      await shot(t, 'add-media');
      await t.tap(find.byIcon(Icons.close).last); // close the speed dial
      await settle(t, 800);
      await back();
    }, failed);

    // 4. Kids Mode settings panel opened.
    await step(t, 'kids-mode-panel', () async {
      await tapText(t, l.titleKidsMode, ms: 1500);
      await shot(t, 'kids-mode-panel');
      await tapText(t, l.titleKidsMode, ms: 1000);
    }, failed);

    // 5. NFC-only Kids Mode, idle and after a card was attached.
    await step(t, 'kids-nfc', () async {
      await tapText(t, l.startKidsMode, ms: 2500);
      await shot(t, 'kids-nfc');
      // A few plays so History has a Top 5.
      for (final c in [...lauti.currentSet.cards, ...lauti.currentSet.cards.take(2)]) {
        nfc.attachCard(c.cardId);
        await settle(t, 1500);
      }
      await leaveKidsMode();
    }, failed);
    await step(t, 'couple-sheet', () async {
      await t.tap(find.byIcon(Icons.more_vert).last);
      await settle(t, 1000);
      await shot(t, 'set-menu');
      await tapText(t, l.textCoupleSet, ms: 2500);
      await shot(t, 'couple-sheet');
      await closeSheet(t);
    }, failed);
    await step(t, 'back-from-bedtime', () => back(), failed);

    // 6. Car trips: audio buttons Kids Mode.
    await step(t, 'kids-buttons', () async {
      await openSet('car-trips');
      await tapText(t, l.startKidsMode, ms: 2000);
      nfc.attachCard(lauti.currentSet.cards.first.cardId);
      await settle(t, 2500);
      await shot(t, 'kids-buttons');
      await leaveKidsMode();
      await back();
    }, failed);

    // 7. Big kids: card list Kids Mode.
    await step(t, 'kids-list', () async {
      await openSet('big-kids');
      await shot(t, 'set-big-kids');
      await tapText(t, l.startKidsMode, ms: 3000);
      await shot(t, 'kids-list');
      await tapText(t, demoLang == 'de' ? 'Die geheimnisvolle Insel' : 'Mystery Island',
          ms: 3000);
      await shot(t, 'kids-list-playing');
      await leaveKidsMode();
      await back();
    }, failed);

    // 8. Join screen (scan code).
    await step(t, 'join', () async {
      await openDrawerItem(l.sets);
      await t.tap(find.text(l.buttonAdd).last);
      await settle(t, 1000);
      await shot(t, 'sets-add');
      await tapText(t, l.textJoinCoupledSet, ms: 2500);
      await shot(t, 'join');
      await tapText(t, l.buttonTextCancel,
          ms: 1000);
    }, failed);

    // 9. History and settings.
    await step(t, 'history', () async {
      await openDrawerItem(l.history);
      await settle(t, 1500);
      await shot(t, 'history');
    }, failed);
    await step(t, 'settings', () async {
      await openDrawerItem(l.extras);
      await settle(t, 1500);
      await shot(t, 'settings');
      await tapText(t, l.textMusicServer, ms: 1500);
      await t.enterText(find.byType(TextField).at(0), 'https://music.example.org');
      await t.enterText(find.byType(TextField).at(1), 'family');
      await t.enterText(find.byType(TextField).at(2), 'secret');
      FocusManager.instance.primaryFocus?.unfocus();
      await shot(t, 'music-server');
      await back();
    }, failed);

    // 10. Only for explaining the lock: no own password yet.
    await step(t, 'password', () async {
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove('password');
      await PasswordService.initialize();
      await openDrawerItem(l.extras);
      await tapText(t, l.titlePassword, ms: 1500);
      await shot(t, 'password-settings');
      await back();
      await openSet('bedtime');
      await tapText(t, l.startKidsMode, ms: 2500);
      await shot(t, 'kids-default-lock');
      await leaveKidsMode();
    }, failed);

    // ignore: avoid_print
    print('TAKEN ${taken.join(' ')}\nFAILED ${failed.join(' ')}');
  });
}
