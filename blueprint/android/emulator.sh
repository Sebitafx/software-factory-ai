#!/usr/bin/env bash
# CI en Ubuntu con Android SDK y KVM. Se arranca desde la raíz de la app.
set -euo pipefail
export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$PATH"
sudo chown "$USER" /dev/kvm
export ANDROID_AVD_HOME="$RUNNER_TEMP/avds"
export ANDROID_USER_HOME="$RUNNER_TEMP/android-home"
mkdir -p "$ANDROID_AVD_HOME" "$ANDROID_USER_HOME"
image="system-images;android-34;default;x86_64"
sdkmanager "emulator" "platforms;android-35" "build-tools;35.0.0" "$image" >/dev/null
echo no | avdmanager create avd -f -n aula -k "$image" -p "$ANDROID_AVD_HOME/aula.avd"
test -s "$ANDROID_AVD_HOME/aula.avd/config.ini"
printf 'avd.ini.encoding=UTF-8\npath=%s/aula.avd\ntarget=android-34\n' "$ANDROID_AVD_HOME" > "$ANDROID_AVD_HOME/aula.ini"
emulator -list-avds | grep -Fx aula
emulator -avd aula -no-window -no-audio -no-boot-anim -gpu swiftshader_indirect -no-snapshot -memory 2048 > /tmp/avd.log 2>&1 &
pid=$!
trap 'kill "$pid" || true' EXIT
adb start-server
for attempt in {1..100}; do
  if ! kill -0 "$pid" 2>/dev/null; then tail -60 /tmp/avd.log; exit 1; fi
  if [[ $(adb shell getprop sys.boot_completed 2>/dev/null | tr -d "\r") == 1 ]]; then break; fi
  sleep 3
done
[[ $(adb shell getprop sys.boot_completed | tr -d "\r") == 1 ]] || { tail -60 /tmp/avd.log; exit 1; }
adb shell input keyevent 82
if [[ $# == 1 ]]; then
  if [[ "${ONLINE_PREVIEW:-}" == 1 ]]; then
    adb shell wm size 1080x2340
    adb shell wm density 400
  fi
  adb install "$1"
  pkg=$("$ANDROID_HOME/build-tools/35.0.0/aapt" dump badging "$1" | sed -n "s/^package: name='\([^']*\)'.*/\1/p")
  adb shell am start -W -n "$pkg/pe.factory.mobile.MainActivity"
  sleep 5
  adb shell pidof "$pkg"
  if [[ "${ONLINE_PREVIEW:-}" == 1 ]]; then
    for attempt in {1..18}; do
      adb shell uiautomator dump /sdcard/state.xml >/dev/null
      if adb exec-out cat /sdcard/state.xml | grep -F 'En línea' > /dev/null; then
        adb exec-out screencap -p > installed.png
        exit 0
      fi
      sleep 6
    done
    adb exec-out screencap -p > installed.png
    exit 1
  fi
  adb exec-out screencap -p > installed.png
  exit 0
fi
export DB_PATH="$RUNNER_TEMP/emulator.sqlite"
python -m uvicorn backend.main:app --port 8080 >/tmp/api.log 2>&1 &
curl -fsS --retry 8 --retry-all-errors --retry-delay 1 http://127.0.0.1:8080/health
adb reverse tcp:8080 tcp:8080
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
adb install -t android/build/outputs/apk/debug/*-debug.apk
adb install -t android/build/outputs/apk/androidTest/debug/*-androidTest.apk
instrument=$(adb shell pm list instrumentation | tr -d '\r' | sed -n 's|^instrumentation:\(pe.factory.[^ ]*AndroidJUnitRunner\).*|\1|p')
test -n "$instrument"
adb shell am instrument -w "$instrument" | tee /tmp/results.txt
grep -Eq '^OK [(][1-9][0-9]* tests?[)]' /tmp/results.txt || {
  tail -40 /tmp/api.log
  adb logcat -d -b crash | tail -60
  exit 1
}
