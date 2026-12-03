# 10. Записи SD

[Оглавление](../README.md)

STATIC, `CMD.IOCTRL_USER_IPCAM_LISTEVENT`, `STimeDay`, `SAvEvent2`, `Connect`.
Запрос 792 — 24 байта: channel uint32, начальная и конечная даты по 8 байт,
4 нулевых байта. Ответ 793:

| Смещение | Поле |
|---:|---|
| 0 | 4 байта, смысл не установлен |
| 4 / 8 / 12 | channel / total / count, uint32 |
| 16 / 17 | index / endflag, байты |
| 18 | 2 резервных байта |
| 20 | count записей по 12 байт: дата, event, status, signed int16 recTime |

Дата — uint16 LE год, затем month, day, weekday, hour, minute, second.
SDK завершает список при endflag=1. Единица recTime и часовой пояс даты
не установлены. [Парсер страницы](../v360_client/archive.py) сверяет count
с размером фактического буфера до выделения записей. [Фикстура](../fixtures/sd-page.hex)
синтетическая.

STATIC. 794/795 управляет воспроизведением через op 16 start, 1 stop,
0 pause, 6 seek. Запрос имеет три 32-битных поля, одну дату, два
однобайтных поля и младшие 16 бит userId. Ответ 795 хранит operation @4,
result @8, totalTime @12, speed @14. Календарь 1287/1288 возвращает
diskFlag @4 и 32 байта flags @8. Маска календаря и воспроизведение SD
на реальной карте не проверены.
