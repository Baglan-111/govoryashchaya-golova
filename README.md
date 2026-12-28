# Говорящая голова — рилс с вашим двойником HeyGen

Скилл для Claude Code: от темы до готового вертикального ролика и обложки. Claude находит факты с источниками, пишет сценарий с хуком, озвучивает его вашим цифровым двойником HeyGen, вырезает голову, монтирует, сводит звук, проверяет ролик и предлагает 5 обложек. На монтаже вы выбираете стиль, цвет, поведение головы и звук из готовых вариантов.

Работает на Mac с процессором Apple (M1 и новее). Нужен аккаунт HeyGen с доступом к API: двойник и озвучка платные по тарифу HeyGen.

## Установка одной фразой
Откройте Claude Code и отправьте:

> Установи скилл по инструкции из https://github.com/Baglan-111/govoryashchaya-golova — склонируй репозиторий и выполни `For share/govoryashchaya-golova/INSTALL.md` по шагам.

Claude проверит компьютер, скажет, чего не хватает, поставит программы после вашего «да» и попросит вас сделать только то, что нельзя сделать за вас: ввести пароль от Mac и положить ключ HeyGen. В конце он проверит, что всё работает.

После установки скажите Claude: «сделай рилс с двойником».

## Что внутри
- [`For share/govoryashchaya-golova/INSTALL.md`](For%20share/govoryashchaya-golova/INSTALL.md) — пошаговая установка для Claude, её можно пройти и руками.
- [`For share/govoryashchaya-golova/README.md`](For%20share/govoryashchaya-golova/README.md) — что умеет скилл, требования, чего в пакете нет, лицензии.
- [`For share/govoryashchaya-golova/SKILL.md`](For%20share/govoryashchaya-golova/SKILL.md) — сам скилл.

Код — MIT. Сторонние компоненты (HeyGen, MatAnyone 2, Stable Audio, GSAP, Montserrat) — по своим лицензиям, подробности в README скилла.
