# Говорящая голова — скилл для Claude Code

Скилл ведёт Claude Code через весь путь вертикального ролика (Reels, Shorts, TikTok) с вашим цифровым двойником HeyGen: тема → факты с источниками → сценарий с хуком → рендер двойника → вырезка головы → монтаж → звук → самопроверка → подпись и 5 обложек.

На монтаже вы выбираете, а не получаете один шаблон. На каждой развилке Claude собирает варианты, сводит их в один лист и спрашивает номер:

| Развилка | Варианты |
|---|---|
| Стиль (пробы по 5 с) | 1 «3D-коллаж», 2 «Mono» (печатная машинка + живые фото), 3 «Лицо эксперта», 4 «Сплит» |
| Цвет головы | «Плёнка ч/б» или «Как снято» |
| Голова в кадре (для Mono) | A «Камера», B «Уходит и возвращается», C «Портрет на карточке» |
| Звук | 1 «Тихий фоли + подложка», 2 «То же + мягкие нарастания», 3 «Только голос» |

Сказали «реши сам» — Claude берёт ваш прошлый выбор из `settings.json` или рекомендует вариант с причиной.
Платные шаги (создание двойника, рендер в HeyGen) Claude делает только после вашего «да» с ценой.

## Требования
- Mac на Apple Silicon, macOS 12 или новее: распознавание лица и силуэта — Apple Vision, распознавание речи — MLX.
- [Claude Code](https://claude.com/claude-code).
- Аккаунт HeyGen с доступом к API и ключ в `HEYGEN_API_KEY` (переменная окружения или строка `export HEYGEN_API_KEY=...` в `~/.zshrc`). Создание двойника и рендер платные, по тарифу HeyGen.
- Xcode Command Line Tools (`xcode-select --install`) — собрать программы Vision.
- `ffmpeg` с libvpx (`brew install ffmpeg`).
- Python 3 с `pillow` и `numpy` (`python3 -m pip install --user pillow numpy`); для звуков из своих файлов без Stable Audio — ещё `soundfile`.
- Node.js 22.19 или новее — сборка и рендер идут через `npx hyperframes@0.10.12`; при подготовке он скачивает свой Chrome для рендера (≈400 МБ).
- `uv` и `mlx_whisper` в `~/.local/bin` (`brew install uv`, `uv tool install mlx-whisper`); модель Whisper ≈1,6 ГБ скачается при первом ролике.
- Google Chrome — рендер обложек.
- По желанию, для чистой вырезки головы на сложном фоне (кресло за спиной): [MatAnyone 2](https://github.com/pq-yang/MatAnyone2) в `~/models/matanyone2-src/repo`, веса `pretrained_models/matanyone2.pth`, своё окружение `~/models/matanyone2-src/.venv` с PyTorch (MPS). **Лицензия S-Lab — только некоммерческое использование.**
- По желанию, для звуков фоли и подложки: [Stable Audio 3 Small SFX в формате MLX](https://huggingface.co/mlx-community/stable-audio-3-small-sfx) (≈3,5 ГБ) в `~/models/stable-audio/sa3-sfx` и окружение `~/models/stable-audio/.venv` с `mlx-audio==0.6.10`. Лицензия — Stability AI Community License.

## Установка
Проще всего — поручить Claude Code. Отправьте ему:

> Установи скилл по инструкции из https://github.com/Baglan-111/govoryashchaya-golova — склонируй репозиторий и выполни `For share/govoryashchaya-golova/INSTALL.md` по шагам.

В [INSTALL.md](INSTALL.md) все шаги с командами и проверками: что поставить, откуда скачать ассеты, как собрать программы распознавания, куда положить ключ HeyGen, как найти ID своего двойника. Его можно пройти и руками.
Проверка готовности в любой момент: `zsh ~/.claude/skills/govoryashchaya-golova/scripts/engine/doctor.sh`.

## Первый запуск
Скажите Claude «сделай рилс с двойником». Настройки (двойник, ниша блога, запретные темы, прошлый выбор монтажа) лежат в `settings.json` рядом с `SKILL.md`; образец — `settings.example.json`.

## Чего здесь нет
- **Двойника.** Нужен свой в HeyGen: готовый из кабинета или созданный `twin_create.py` из вашего видео (платно).
- **Ассетов и моделей.** GSAP, Montserrat, MatAnyone 2, Stable Audio, Whisper и Chrome для рендера скачиваются при установке (INSTALL.md, шаги 5, 6, 9).
- **Готовых программ.** Программы Apple Vision лежат исходниками в `scripts/engine/src` и собираются `build_bin.sh`.
- **Windows и Linux.** Apple Vision и MLX работают только на Mac.
- **Готового монтажа под любой ролик.** Скрипты сборки — шаблоны с таймингами и сценами примера (ролик про историю Claude, 46 с). Claude копирует их в папку вашего ролика и переписывает сцены и моменты под ваш сценарий; движок при этом не меняется.
- **Других языков из коробки.** Озвучка и распознавание слов настроены на русский (`--language ru` в `prep_twin.sh`, словарь чтений в `make_spec.py`).
- **Публикации в соцсети.** Скилл отдаёт файлы: ролик, лёгкую копию, подпись, обложку.

## Лицензия
Код этого репозитория — MIT (файл `LICENSE`). Сторонние компоненты — по своим лицензиям: HeyGen (условия сервиса), MatAnyone 2 (S-Lab, некоммерческая), Stable Audio 3 (Stability AI Community), GSAP (GreenSock Standard License), Montserrat (SIL Open Font License).
