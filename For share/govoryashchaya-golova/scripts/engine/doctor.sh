#!/bin/zsh
# doctor.sh [--api]: готов ли Mac к скиллу. Каждая строка — ✓ или ✗ с командой исправления (INSTALL.md, шаг в скобках).
# Обязательное считается в код выхода (0 = всё готово), «по желанию» — нет. --api: проверить ключ HeyGen бесплатным запросом
# профиля HeyGen. Ключ не печатается никогда.
E=${0:a:h}; SK=${E:h:h}; FAIL=0
# Homebrew, поставленный в этой же сессии, ещё не в PATH — подключаем сами (как это делает ~/.zprofile)
command -v brew >/dev/null || { [[ -x /opt/homebrew/bin/brew ]] && eval "$(/opt/homebrew/bin/brew shellenv)"; }
ok()   { print -r -- "✓ $1"; }
bad()  { print -r -- "✗ $1 → $2"; FAIL=$((FAIL+1)); }
opt()  { print -r -- "· $1 → $2 (по желанию)"; }
vge()  { [[ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" == "$2" ]]; }   # версия $1 >= $2

print -- "— Обязательное"
[[ "$(uname -s) $(uname -m)" == "Darwin arm64" ]] && ok "Mac на Apple Silicon" || bad "нужен Mac на Apple Silicon (сейчас: $(uname -sm))" "на этом компьютере скилл не работает (шаг 1)"
MV=$(sw_vers -productVersion 2>/dev/null); vge "${MV:-0}" 12 && ok "macOS $MV" || bad "macOS ${MV:-?}, нужна 12+" "обновить macOS (шаг 1)"
xcrun --find swiftc >/dev/null 2>&1 && ok "Xcode Command Line Tools (swiftc)" || bad "нет swiftc" "xcode-select --install — пользователь жмёт «Установить» (шаг 4)"
command -v brew >/dev/null && ok "Homebrew" || bad "нет Homebrew" "пользователь ставит сам по команде с brew.sh (шаг 4)"
if command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null; then
  ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libvpx-vp9 && ok "ffmpeg с libvpx-vp9" || bad "ffmpeg без libvpx-vp9" "brew reinstall ffmpeg (шаг 4)"
else bad "нет ffmpeg" "brew install ffmpeg (шаг 4)"; fi
python3 -c "import PIL, numpy" 2>/dev/null && ok "python3: pillow, numpy" || bad "python3 без pillow/numpy" "python3 -m pip install --user pillow numpy (шаг 4)"
NV=$(node -v 2>/dev/null | tr -d v); vge "${NV:-0}" 22.19 && ok "Node.js $NV" || bad "Node.js ${NV:-нет}, нужен 22.19+" "brew install node (шаг 4)"
command -v uv >/dev/null && ok "uv" || bad "нет uv" "brew install uv (шаг 4)"
[[ -x ~/.local/bin/mlx_whisper ]] && ok "mlx_whisper в ~/.local/bin" || bad "нет ~/.local/bin/mlx_whisper" "uv tool install mlx-whisper (шаг 4)"
[[ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]] && ok "Google Chrome" || bad "нет Google Chrome (рендер обложек)" "brew install --cask google-chrome (шаг 4)"
miss=()
[[ -s $SK/assets/gsap.min.js ]] || miss+=gsap.min.js
for w in 400 600 700 800 900; do [[ -s $SK/assets/fonts/Montserrat-$w.ttf ]] || miss+=Montserrat-$w.ttf; done
(( ${#miss} )) && bad "нет ассетов: ${miss[*]}" "команды из шага 5" || ok "ассеты: gsap и Montserrat"
miss=(); for b in face_eyes_mid face_mouth person_mask; do [[ -x $E/bin/$b ]] || miss+=$b; done
(( ${#miss} )) && bad "не собраны: ${miss[*]}" "zsh $E/build_bin.sh (шаг 6)" || ok "программы Vision собраны"
hf=(~/.cache/hyperframes/chrome/*/*/*/chrome-headless-shell(N))
(( ${#hf} )) && ok "браузер для рендера (HyperFrames)" || bad "нет браузера для рендера" "cd ~ && npx --yes hyperframes@0.10.12 browser ensure (шаг 6)"
if [[ -n "$HEYGEN_API_KEY" ]] || grep -qE '^\s*export\s+HEYGEN_API_KEY=' ~/.zshrc 2>/dev/null; then
  ok "ключ HeyGen найден (значение не показываю)"
  if [[ "$1" == "--api" ]]; then
    python3 - "$E" <<'PY' && ok "ключ HeyGen рабочий" || bad "ключ HeyGen не принят" "проверить ключ на platform.heygen.com/api-keys (шаг 7)"
import sys; sys.path.insert(0, sys.argv[1])
from twin_create import api, api_key
d = api('GET', '/v3/users/me', api_key()).get('data')
sys.exit(0 if d else 1)
PY
  fi
else bad "нет HEYGEN_API_KEY" "пользователь сам добавляет строку в ~/.zshrc (шаг 7)"; fi
if [[ -s $SK/settings.json ]] && python3 -c "import json,sys;d=json.load(open(sys.argv[1]));sys.exit(0 if all(d.get(k) and '<' not in d[k] for k in ('avatar_id','voice_id')) else 1)" $SK/settings.json 2>/dev/null
then ok "settings.json: двойник указан"; else bad "нет settings.json с avatar_id и voice_id" "шаги 8 и 10"; fi

print -- "— По желанию"
M=~/models/matanyone2-src
if [[ -s $M/repo/pretrained_models/matanyone2.pth ]] && $M/.venv/bin/python -c "import torch, cv2, hydra, omegaconf; assert torch.backends.mps.is_available()" 2>/dev/null
then ok "MatAnyone 2 (вырезка головы на сложном фоне)"; else opt "MatAnyone 2 не готов" "шаг 9а"; fi
A=~/models/stable-audio
if [[ -s $A/sa3-sfx/model.safetensors ]] && $A/.venv/bin/python -c "import mlx_audio, soundfile" 2>/dev/null
then ok "Stable Audio 3 SFX (звуки фоли)"; else opt "Stable Audio не готов" "шаг 9б"; fi
$A/.venv/bin/python -c "import soundfile, numpy" 2>/dev/null || python3 -c "import soundfile" 2>/dev/null \
  && ok "звуковые пробы: python с soundfile" || opt "нет python с soundfile для звуковых проб" "шаг 9б или python3 -m pip install --user soundfile"

print
(( FAIL )) && print -- "Не готово, обязательных пунктов: $FAIL." || print -- "Готово: скилл можно запускать."
exit $FAIL
