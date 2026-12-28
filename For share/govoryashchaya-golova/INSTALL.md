# Установка скилла «Говорящая голова» — инструкция для Claude Code

Ты — Claude Code на компьютере пользователя. Он попросил установить этот скилл. Пройди шаги по порядку: после каждого шага проверяй результат командой, а не на слово. Пользователь может быть не программистом: говори с ним коротко и результатом («ffmpeg стоит, осталось два пункта»), без лишних терминов.

## Правила
- **Каждая команда — самодостаточная.** Каждый вызов Bash — новая оболочка: переменные из прошлого вызова не сохраняются. Поэтому все пути ниже полные, а блоки в одной рамке выполняй одним вызовом.
- **Homebrew в этой сессии.** Если Homebrew ставили во время установки, твоя оболочка его не видит. Поэтому команды ниже, которым нужны программы из Homebrew, начинаются с префикса
  `command -v brew >/dev/null || eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null)";`
  Он подключает Homebrew, только если его не видно, — так же делает `doctor.sh`. Поэтому проверка и установка видят один и тот же `python3`. Копируй команды целиком, с префиксом.
- **Установка программ — одним вопросом.** После шага 3 покажи один список: обязательное (`✗`) и необязательное (`·`), что это даёт и сколько весит. Пользователь отвечает один раз; дальше ставь только то, на что он сказал «да».
- **Ключ HeyGen пользователь кладёт сам.** Не проси вставить ключ в чат, не записывай его сам, не выводи на экран, не открывай `~/.zshrc` для чтения.
- **Платное** (создание двойника в HeyGen) — только после «да» с ценой.
- **Пароль от Mac и системные окна** (установка Homebrew) — делает пользователь: ты даёшь точную команду и ждёшь «готово».

## Шаг 1. Подходит ли компьютер
`uname -sm` → должно быть `Darwin arm64`; `sw_vers -productVersion` → 12 или новее.
Не так — остановись и объясни: скилл работает только на Mac с процессором Apple (M1 и новее), потому что лицо и силуэт распознаёт Apple Vision, а речь — MLX.

## Шаг 2. Скопировать скилл
Проверь, установлен ли скилл: `ls ~/.claude/skills/govoryashchaya-golova/SKILL.md`.

**Не установлен** — одной командой:
```bash
D=$(mktemp -d) && git clone --depth 1 https://github.com/Baglan-111/govoryashchaya-golova.git "$D/repo" && mkdir -p ~/.claude/skills && cp -R "$D/repo/For share/govoryashchaya-golova" ~/.claude/skills/ && rm -rf "$D" && ls ~/.claude/skills/govoryashchaya-golova/SKILL.md
```
Репозиторий уже скачан пользователем — то же самое, но вместо `git clone` скопируй из его папки `For share/govoryashchaya-golova`.

**Установлен** (обновление) — спроси, заменить ли. После «да» одной командой: `settings.json` и `twin-state.json` сначала копируются в `~/.claude/govoryashchaya-golova-backup` (там и остаются — если что-то сорвётся, они не пропадут), старая версия уходит целиком, копии возвращаются. Потом заново шаги 5 и 6: ассеты и программы распознавания лежали в старой папке.
```bash
S=~/.claude/skills/govoryashchaya-golova && B=~/.claude/govoryashchaya-golova-backup && mkdir -p $B && { for f in settings.json twin-state.json; do [ -f $S/$f ] && cp $S/$f $B/; done; true; } && D=$(mktemp -d) && git clone --depth 1 https://github.com/Baglan-111/govoryashchaya-golova.git "$D/repo" && rm -rf $S && cp -R "$D/repo/For share/govoryashchaya-golova" $S && cp $B/*.json $S/ 2>/dev/null; rm -rf "$D"; ls $S $B
```

## Шаг 3. Чего не хватает
```bash
zsh ~/.claude/skills/govoryashchaya-golova/scripts/engine/doctor.sh
```
Каждая строка: `✓` готово, `✗` обязательно (в скобках — номер шага ниже), `·` по желанию. Сразу после установки скилла `✗` будет как минимум у ассетов, программ распознавания, ключа HeyGen и `settings.json` — их делают шаги 5–10, это нормально.
Составь для пользователя **один** список: что поставить из шага 4 (только `✗`), и по желанию — MatAnyone 2 и Stable Audio из шага 9 (что дают, объём, лицензия). Отказ от Stable Audio — добавь в список `soundfile` (≈1 МБ), чтобы работали звуки из своих файлов. Спроси один раз.

## Шаг 4. Программы
Ставь только то, что отмечено `✗` и одобрено.

**Homebrew** — только если doctor показал `✗` у Homebrew. Делает пользователь в Терминале: установщик один раз спросит пароль от Mac (нужна учётная запись администратора; пароль вводится в Терминале, в чат его не проси). Homebrew уже стоит — пароль не нужен, этот пункт пропусти. Дай ему команду:
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```
В конце установщик покажет строки `eval …` («Next steps») — пусть выполнит и их, потом напишет «готово». Xcode Command Line Tools установщик Homebrew ставит сам.

**Xcode Command Line Tools** (если Homebrew уже был, а `swiftc` нет) — пользователь: `xcode-select --install` → в окне «Установить».

Остальное ставишь ты, каждое — одной командой:
```bash
command -v brew >/dev/null || eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null)"; brew install ffmpeg node uv
```
(из `ffmpeg node uv` оставь только недостающее)
```bash
command -v brew >/dev/null || eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null)"; python3 -m pip install --user pillow numpy || python3 -m pip install --user --break-system-packages pillow numpy
```
(вторая половина срабатывает, если `python3` из Homebrew отказывает с `externally-managed-environment`)
```bash
command -v brew >/dev/null || eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null)"; uv tool install mlx-whisper && ls ~/.local/bin/mlx_whisper
```
(речь → слова; модель `whisper-large-v3-turbo` ≈1,6 ГБ скачается сама при первом ролике)
```bash
command -v brew >/dev/null || eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null)"; brew install --cask google-chrome
```
(рендер обложек; или пользователь скачивает Chrome с google.com/chrome)

## Шаг 5. Ассеты
GSAP и шрифт Montserrat не лежат в репозитории (у них свои лицензии). Одной командой:
```bash
A=~/.claude/skills/govoryashchaya-golova/assets && mkdir -p $A/fonts && curl -fsSL -o $A/gsap.min.js https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js && for p in 400:Regular 600:SemiBold 700:Bold 800:ExtraBold 900:Black; do curl -fsSL -o $A/fonts/Montserrat-${p%%:*}.ttf https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-${p##*:}.ttf || echo "не скачался ${p##*:}"; done; head -c 40 $A/gsap.min.js; echo; file $A/fonts/*.ttf
```
Должно быть: начало `/*!` и `GSAP 3.15.0`, пять строк `TrueType Font data`.

## Шаг 6. Программы распознавания и браузер для рендера
```bash
zsh ~/.claude/skills/govoryashchaya-golova/scripts/engine/build_bin.sh
```
Три строки `ok bin/…`. Ошибка про `swiftc` — Xcode Command Line Tools (шаг 4).
```bash
command -v brew >/dev/null || eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null)"; cd ~ && npx --yes hyperframes@0.10.12 browser ensure
```
Монтаж собирается в HyperFrames: команда скачивает его пакет (≈30–40 МБ) и отдельный Chrome для рендера (≈400 МБ, в `~/.cache/hyperframes`), настройки кладёт в `~/.hyperframes/`. Не сделать сейчас — скачается при первом ролике.
HyperFrames собирает статистику использования (при первом запуске сам пишет об этом). Скажи пользователю; не хочет — выключи: `cd ~ && npx --yes hyperframes@0.10.12 telemetry disable`.

## Шаг 7. Ключ HeyGen
Нужен аккаунт HeyGen с доступом к API (ключ выдаётся на странице ниже; есть ли доступ на тарифе пользователя — видно там же). Скажи пользователю:
1. Открыть https://platform.heygen.com/api-keys, создать или скопировать ключ.
2. Открыть файл настроек командой в Терминале: `touch ~/.zshrc && open -e ~/.zshrc`.
3. В конце файла с **новой строки** вставить `export HEYGEN_API_KEY=ваш_ключ` (без пробелов вокруг `=`), сохранить (⌘S) и закрыть.
4. Написать «готово».
Так ключ не попадёт ни в чат, ни в историю Терминала.
На странице ключей нет доступа к API или ключ не выдаётся — дальше скилл не пойдёт: скажи пользователю, что нужен доступ к API HeyGen, а тариф он выбирает сам.
Проверка (бесплатный запрос профиля, ключ не печатается):
```bash
zsh ~/.claude/skills/govoryashchaya-golova/scripts/engine/doctor.sh --api
```
→ `✓ ключ HeyGen рабочий`.

## Шаг 8. Двойник
```bash
python3 ~/.claude/skills/govoryashchaya-golova/scripts/engine/twin_list.py
```
Только читает. По строке на каждого двойника пользователя: `avatar_id`, `voice_id`, имя, статус, движки, ссылка на превью. Один — бери его. Несколько — имена бывают одинаковыми: скачай превью `python3 ~/.claude/skills/govoryashchaya-golova/scripts/engine/twin_list.py --previews ~/.claude/skills/govoryashchaya-golova/twin-previews` (пути к картинкам — в поле `preview_file`), посмотри их сам и покажи пользователю номер, имя и картинку, спроси, какой. Нужен `status: completed`.
- `voice_id` — голос, который HeyGen привязал к образу по умолчанию. Если двойник создавался без клона голоса, это может быть стандартный голос HeyGen: спроси пользователя, его ли это голос.
- Движок: автор собирал и проверял скилл на `avatar_iii`. Если он есть в `engines` — бери его. Других движков (`avatar_iv`, `avatar_v` и новее) скрипт рендера тоже принимает, но вырезку головы и монтаж на них автор не проверял, а цена у них может быть другой. Предложи пользователю и запиши выбранный.

Двойника нет — выбирает пользователь:
- создать в веб-кабинете HeyGen (требования к видео-образцу и согласию — в справке HeyGen по Digital Twin) и снова запустить `twin_list.py`;
- создать скриптом из своего видео. Скрипт загружает видео бесплатно и останавливается перед платным созданием. Цену он не показывает: пусть пользователь посмотрит её в своём тарифе HeyGen, назови её и спроси «да». Первый запуск:
  ```bash
  cd ~/.claude/skills/govoryashchaya-golova && python3 scripts/engine/twin_create.py <путь к видео.mp4> --name "<имя>" --state twin-state.json
  ```
  После «да» — та же команда с `--yes`, запусти её в фоне. Скрипт создаст двойника, выведет `consent_url` (ссылка на согласие, действует 24 часа) и до 20 минут ждёт готовности. Сразу передай ссылку пользователю: он открывает её и подтверждает. Не дождался — повтор той же команды с `--yes` продолжит с места остановки и второй раз не оплачивает. ID образа и голоса — в `twin-state.json` (`look_id`, `voice_id`).

## Шаг 9. По желанию (если пользователь согласился на шаге 3)
**а) MatAnyone 2** — чистая вырезка головы, когда за спиной кресло или сложный фон. Лицензия S-Lab: **только некоммерческое использование**. Объём: веса 141 МБ + окружение с PyTorch (порядка гигабайта); `uv` сам скачает Python 3.12, если его нет.
```bash
command -v brew >/dev/null || eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null)"; M=~/models/matanyone2-src && mkdir -p $M && git clone --depth 1 https://github.com/pq-yang/MatAnyone2.git $M/repo && mkdir -p $M/repo/pretrained_models && curl -fL -o $M/repo/pretrained_models/matanyone2.pth https://github.com/pq-yang/MatAnyone2/releases/download/v1.0.0/matanyone2.pth && uv venv --python 3.12 $M/.venv && uv pip install --python $M/.venv/bin/python torch==2.15.0 torchvision==0.29.2 imageio==2.38.2 opencv-python-headless hydra-core omegaconf huggingface-hub scipy tqdm pillow requests && stat -f %z $M/repo/pretrained_models/matanyone2.pth && $M/.venv/bin/python -c "import torch;print(torch.backends.mps.is_available())"
```
Должно быть: `141429115` и `True`.

**б) Stable Audio 3 Small SFX** — бесплатные звуки бумаги, штампа, подложки прямо на Mac. Лицензия Stability AI Community License; модель открыта без входа на Hugging Face. Объём ≈3,5 ГБ. Версия `mlx-audio` закреплена: на ней проверен `sfx_gen.py`.
```bash
command -v brew >/dev/null || eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null)"; A=~/models/stable-audio && mkdir -p $A && uv venv --python 3.12 $A/.venv && uv pip install --python $A/.venv/bin/python mlx-audio==0.6.10 soundfile numpy && uvx --from huggingface_hub hf download mlx-community/stable-audio-3-small-sfx --local-dir $A/sa3-sfx
```
Без Stable Audio звук делается из своих файлов (тогда нужен `python3 -m pip install --user soundfile`) или ролик идёт только с голосом.

## Шаг 10. Настройки
Спроси пользователя: о чём его блог (одной фразой) и каких тем касаться нельзя (работодатель, проекты под NDA, семья…). Запиши `~/.claude/skills/govoryashchaya-golova/settings.json` по образцу `settings.example.json`: `avatar_id` и `voice_id` из шага 8, `engine` — выбранный движок, `niche`, `taboo`, `"montage": {}`.

## Шаг 11. Финальная проверка
```bash
zsh ~/.claude/skills/govoryashchaya-golova/scripts/engine/doctor.sh --api
```
Нужно: ни одного `✗`, последняя строка «Готово: скилл можно запускать.» Есть `✗` — вернись к шагу из скобок.

Скажи пользователю:
- что установлено и чего нет (например, без MatAnyone вырезка работает на простом фоне, без Stable Audio — звук свой или только голос);
- как запустить: «сделай рилс с двойником» или «сделай рилс про <тема>»;
- **начать новый разговор в Claude Code перед первым роликом**: список скиллов и пути к программам, поставленным сейчас, читаются при старте.
