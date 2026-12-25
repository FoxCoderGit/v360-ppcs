<p align="center"><img src="assets/banner.svg" alt="Баннер v360-ppcs" width="100%"></p>

<p align="center">🌐 <a href="README.md">English</a> · <a href="README.ru.md">Русский</a></p>

<h1 align="center">V360 Pro PPCS Client</h1>

<p align="center">Экспериментальный независимый Python-клиент для камер V360 Pro PPCS: живой поток H.264/G.711 через собственный ARM64 PPCS runtime.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-client-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/H.264-%2B%20G.711-555555?style=flat-square" alt="H.264 + G.711">
  <img src="https://img.shields.io/badge/runtime-Android%20ARM64-3DDC84?style=flat-square&logo=android&logoColor=white" alt="Android ARM64 runtime">
  <img src="https://img.shields.io/badge/status-experimental%20%2F%20unofficial-orange?style=flat-square" alt="Экспериментальный, неофициальный">
  <img src="https://img.shields.io/badge/notes-in%20Russian-blue?style=flat-square" alt="Исследовательские заметки на русском">
  <img src="https://img.shields.io/github/stars/FoxCoderGit/v360-ppcs?style=flat-square" alt="Звёзды GitHub">
</p>

Руководство на русском языке и Python-код для работы с собственной камерой
V360 Pro вне мобильного приложения. Анализ охватывает
`com.dayunlinks.cloudbirds` 7.2.4/710. Это отдельный протокол PPCS; код HSC
от V380 здесь не используется.

> **Исследовательские заметки написаны на русском языке.** Этот README —
> русскоязычный обзор; подробная спецификация в каталоге `docs/` также
> написана на русском.
>
> Это библиотека и исследовательская реализация — установка одного лишь
> Python-пакета не превращает её в готовый сервис видеонаблюдения. Для
> просмотра нужны собственный APK, нативный PPCS SDK и совместимый Android
> ARM64 runtime; эти бинарники и ключи вендора не распространяются.
> Зависимость от облака вендора сохраняется, а RTSP/ONVIF для проверенной
> камеры не подтверждён.

## Что работает / что не работает

| Возможность | Статус |
| --- | --- |
| Аккаунт | Формирование запросов входа/списка и AES по полям; отправку выполняет вызывающий код |
| Живой просмотр | PPCS через отдельный ARM64-процесс, подтверждение входа, видео и аудио |
| Переподключение | Новый процесс/декодер, ожидание ключевого кадра, задержка 2–60 секунд |
| Управление и SD | Форматы команд восстановлены; работа на устройстве **не подтверждена** |
| Сайт, S3, непрерывная запись | Для V360 пока **не реализовано** |

## Проверено на реальном оборудовании

На собственной камере автора CFMS / type 80: получены H.264 с разрешением
640×720 и G.711 A-law, а FFmpeg декодировал видеокадр. Два последовательных
запуска `LiveSession` дали по 30 видеокадров и 48/49 аудиопакетов и
завершились корректно. Физическое отключение устройства и длительная работа
с восстановлением **пока не тестировались**. Наблюдавшиеся 15 fps / 8 kHz не
гарантируются для других камер.

## Компоненты протокола

```mermaid
flowchart LR
    ACC[Запросы аккаунта<br/>вход / список · AES по полям] --> CLOUD[Облако вендора]
    PY[Python-клиент] -->|отдельный процесс| RT[Ваш ARM64 PPCS runtime<br/>нативный SDK, не входит в комплект]
    RT <--> CAM[Камера V360 Pro<br/>PPCS]
    RT --> MEDIA[Видео H.264 · аудио G.711]
    MEDIA --> REC[Переподключение: новый процесс/декодер,<br/>ожидание ключевого кадра, задержка 2–60 с]
```

## Быстрый старт

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -p 'test_*.py'
```

25 офлайн-тестов покрывают границы пакетов, фрагментацию, AES, отказ во
входе, ожидание ключевого кадра, watchdog при продолжающемся аудио,
повторную сессию, разбор страниц SD и сохранение сырого видео.

С runtime и приватным профилем, подготовленными как описано в руководстве по
быстрому старту, короткий захват на Linux из корня репозитория выглядит так:

```bash
python -m client --profile /private/camera.json --output sample.es --seconds 15
```

Программа печатает подтверждённый кодек и число полученных кадров. Выходной
файл содержит сырой видеопоток без аудио.

## Документация

- [Подключение, runtime и пример живого клиента](docs/quickstart.md) (на русском)
- [Аккаунт, протокол, RPC и метки времени](docs/protocol.md) (на русском)
- [Валидация](VALIDATION.md), [сторонние компоненты](THIRD_PARTY.md),
  [политика секретов](SECURITY.md)

### Спецификация по разделам (на русском)

[Архитектура](docs/01-overview.md) ·
[Cloud API](docs/02-cloud-api.md) ·
[Аутентификация](docs/03-authentication.md) ·
[Криптография](docs/04-cryptography.md) ·
[Транспорт](docs/05-transport.md) ·
[Форматы пакетов](docs/06-packet-format.md) ·
[Видео](docs/07-video.md) ·
[Аудио](docs/08-audio.md) ·
[Каталог команд](docs/09-commands.md) ·
[Записи на SD](docs/10-sd-recordings.md) ·
[Настройки устройства](docs/11-device-settings.md) ·
[События](docs/12-events.md) ·
[Переподключение](docs/13-reconnection.md) ·
[Коды ошибок](docs/14-error-codes.md) ·
[Совместимость](docs/15-compatibility.md) ·
[Результаты валидации](docs/16-validation.md) ·
[Неизвестные моменты](docs/17-unknowns.md)

## Безопасность и правовые замечания

- Неофициальное, независимое, экспериментальное исследование для
  совместимости с **вашей собственной** камерой и аккаунтом. Не связано с
  V360 Pro или её вендором.
- SHA-256 проанализированного APK:
  `0092e5f235768731f6a78383bbef26de865e412c6a83faafc8c89e21817ab53d`.
- Репозиторий не содержит реальных ID, аккаунтов, ключей, записей или
  приватных адресов серверов. Храните профиль камеры в приватном месте
  (вне репозитория).
- Используйте это только с устройствами и аккаунтами, которые принадлежат
  вам или которые вы уполномочены тестировать.

## Другие проекты FoxCoderGit

- [v380-hsc-manual](https://github.com/FoxCoderGit/v380-hsc-manual) — неофициальный мануал по протоколу HSC камеры V380 Pro (на русском) с эталонным Python-клиентом.
- [icsee-funsdk](https://github.com/FoxCoderGit/icsee-funsdk) — неофициальная исследовательская Python-библиотека для iCSee (Xiongmai FunSDK).
- [apk-inspector](https://github.com/FoxCoderGit/apk-inspector) — локальный анализ файлов APK/XAPK/APKM/ZIP в браузере, без загрузки на сервер.
