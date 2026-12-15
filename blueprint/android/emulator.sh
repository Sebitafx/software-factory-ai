#!/usr/bin/env bash
# CI en Ubuntu con Android SDK y KVM. Se arranca desde la raíz de la app.
set -euo pipefail
export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$PATH"
sudo chmod 666 /dev/kvm
image="system-images;android-34;default;x86_64"
sdkmanager "emulator" "platforms;android-35" "build-tools;35.0.0" "$image" >/dev/null
echo no | avdmanager create avd -f -n aula -k "$image" > /dev/null
emulator -avd aula -no-window -noaudio -no-boot-anim -gpu swiftshader_indirect -no-snapshot -memory 2048 > /tmp/avd.log 2>&1 &
pid=$!
trap 'kill "$pid" || true' EXIT
adb start-server
timeout 240 bash -c 'until [[ $(adb shell getprop sys.boot_completed 2>/dev/null | tr -d "\r") == 1 ]]; do sleep 3; done' || { tail -50 /tmp/avd.log; exit 1; }
adb shell input keyevent 82
if [[ $# == 1 ]]; then
  adb install "$1"
  pkg=$("$ANDROID_HOME/build-tools/35.0.0/aapt" dump badging "$1" | sed -n "s/^package: name='\([^']*\)'.*/\1/p")
  adb shell am start -W -n "$pkg/pe.factory.mobile.MainActivity"
  sleep 5
  adb shell pidof "$pkg"
  adb exec-out screencap -p > installed.png
  exit 0
fi
export DB_PATH="$RUNNER_TEMP/emulator.sqlite"
python -m uvicorn backend.main:app --port 8080 >/tmp/api.log 2>&1 &
curl -fsS --retry 8 --retry-all-errors --retry-delay 1 http://127.0.0.1:8080/health
adb reverse tcp:8080 tcp:8080
gradle --no-daemon -p android connectedDebugAndroidTest || { tail -40 /tmp/api.log; exit 1; }
