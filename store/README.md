# Releasing Koora Clash on the App Store and Google Play

The apps are the website's own code, bundled with [Capacitor](https://capacitorjs.com):

| File | What it does |
|---|---|
| `package.json`, `capacitor.config.json` | App id `io.github.yahianassef.kooraclash`, name, plugins |
| `tools/build_app.py` | Builds `www/`: pages, code, today's content, fonts and libraries, all bundled (no code downloaded at run time) |
| `app/native.js` | App-only layer: newest quizzes from the website with an offline fallback, status bar, haptics, Android back button, screen kept on while hosting, daily reminder notification, no club crests |
| `app/assets/` | Icon and splash sources (`python tools/make_app_icons.py` redraws them) |
| `tools/patch_native.py` | Version, Arabic name, export compliance and Android signing for the generated native projects |
| `.github/workflows/mobile.yml` | Builds both apps on GitHub (no Mac or Android Studio needed) |
| `store/listing.md` | Store texts in English and Arabic, keywords, age rating, URLs |
| `privacy.html` | Privacy policy (public at https://yahianassef.github.io/koora-clash/privacy.html) |

`android/`, `ios/`, `www/` and `node_modules/` are generated in CI and not committed.

## Get the builds

GitHub → **Actions** → **Mobile apps** → **Run workflow** (tick *Publish the builds as a GitHub Release*),
or push a tag:

```
git tag v1.0.0 && git push origin v1.0.0
```

Each run produces (under the run's *Artifacts*, and on the Releases page when released):

- `KooraClash-<version>-<build>.aab`: the Google Play upload (signed once the Android secrets are set)
- `KooraClash-<version>-<build>-test.apk`: install directly on any Android phone to test
- `KooraClash-<version>-<build>.ipa`: the App Store build (only once the Apple secrets are set; it's also sent to TestFlight)

Bump `"version"` in `package.json` for every store release. The build number goes up automatically.

## One-time setup

### Google Play ($25 once)

1. Create a developer account at https://play.google.com/console. New personal accounts must run a **closed test with 12+ testers for 14 days** before going to production.
2. Create the upload key on your PC (needs Java, e.g. from Android Studio). Keep the file and passwords somewhere safe:
   ```
   keytool -genkeypair -v -keystore upload.jks -alias upload -keyalg RSA -keysize 2048 -validity 10000
   ```
3. GitHub repo → Settings → Secrets and variables → Actions → add:
   - `ANDROID_KEYSTORE_BASE64`: the file as base64 (PowerShell: `[Convert]::ToBase64String([IO.File]::ReadAllBytes("upload.jks"))`)
   - `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` (`upload`), `ANDROID_KEY_PASSWORD`
4. Create the app in Play Console, enable **Play App Signing**, upload the `.aab` to *Internal testing* first.
5. Fill in: store listing (from `store/listing.md`), privacy policy URL, **Data safety** (no data collected or shared; data not encrypted in transit is *not* applicable; no account), content rating questionnaire, target audience (13+ is simplest; choosing under-13 triggers the Families policy), ads: no.

### Apple App Store ($99 a year)

1. Enrol at https://developer.apple.com/programs/ (as an individual, or as an organisation with a D-U-N-S number).
2. App Store Connect → Apps → **+** → New App: bundle id `io.github.yahianassef.kooraclash` (register it under Certificates, Identifiers & Profiles → Identifiers first), primary language English, add Arabic as a localisation.
3. App Store Connect → Users and Access → Integrations → **App Store Connect API** → generate a key with **Admin** access (needed for cloud signing). Download the `.p8` (only once!).
4. Add GitHub secrets:
   - `APPSTORE_API_KEY_ID`: the key id
   - `APPSTORE_ISSUER_ID`: the issuer id shown on that page
   - `APPSTORE_API_PRIVATE_KEY`: the full text of the `.p8` file
   - `APPLE_TEAM_ID`: Membership details → Team ID
5. Run the workflow with *Upload the iOS build to TestFlight* ticked (or push a `v*` tag). Xcode creates the certificates and profiles automatically.
6. In App Store Connect: fill in the listing from `store/listing.md`, **App Privacy** → "Data Not Collected", age rating → 4+, screenshots, then pick the TestFlight build and **Submit for Review**.

## Screenshots

Take them from the test builds or from the site in a phone-sized browser window:

- iPhone 6.9" (1320 × 2868) or 6.5" (1284 × 2778): 3 to 10 images
- iPad 13" (2064 × 2752), because the app also runs on iPad
- Google Play: 2 to 8 phone screenshots plus a 1024 × 500 feature graphic

Good shots: the landing page, a Career Path round, Who's the Player? clues, the host lobby with its QR code, the daily-quiz calendar. Make one set in Arabic for the Arabic listing.

## Notes for App Review (paste into "App Review Information → Notes")

> Koora Clash is a football trivia game with no login. Solo games work right away from the home screen (Play solo tab).
> To test the party mode with one device: tap Play with friends → Host a game; a room code and QR code appear. On a second device (or a browser at https://yahianassef.github.io/koora-clash/play.html) enter the room code and a nickname to join, then press Start on the host.
> Quizmaster mode (Play with friends → Quizmaster) needs only one device.
> New quiz content (JSON data only, no code) is downloaded daily from our website; the app ships with a bundled copy and works offline for solo play.

## Before every release

1. `python tools/validate_questions.py` prints OK (CI checks this too).
2. Install the `-test.apk` on an Android phone and the TestFlight build on an iPhone. Check: solo games, a full party game with 3+ phones (one on mobile data), Arabic and English, rotating the phone, closing and reopening the app mid-game.
3. Bump `version` in `package.json`, tag `vX.Y.Z`, push the tag.
