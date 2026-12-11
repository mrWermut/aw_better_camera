[Русский](porting-guide.md) | [English](porting-guide.en.md)

# Porting guide: Alan Wake camera offset

Как повторить фикс для **своей** версии `AlanWake.exe` с помощью ИИ и
инструментов обратной разработки. Все адреса ниже — для билда
`v1.07.33.72514`; для другого билда их нужно найти заново.

## 0. Билд и безопасность

- Игра: Alan Wake (2010, PC), Steam appid `108710`.
- Проверенный билд: `Alan Wake - v1.07.33.72514`.
- Оригинальный `AlanWake.exe`: PE32 (x86), ImageBase `0x400000`,
  размер `3 031 040`, SHA-256
  `BA208225A94ECCFD7DE4452DFB4DF8CA9E60885840EDC76A22931416CDBE282E`.
- Exe с запечённым `0.60`: SHA-256
  `5F852132985B48FD4669D0F5BF96ED974666B6A751AD6BAEF8F205BF166EB7B7`.

Сделайте копию `AlanWake.exe` и `.bak` до любых изменений. В публичный
репозиторий бинарник игры не кладите.

## 1. Инструменты

- Python 3.
- `pip install pefile capstone`.
- x32dbg (32-битный отладчик) для проверки/bp.
- Утилита чтения/записи памяти процесса (Python `ctypes` достаточно).

## 2. Карта модулей

| Модуль | Роль |
|---|---|
| `AlanWake.exe` | игровая логика, `TailCamera`, `CameraSet` |
| `ai_sf_Win32.dll` | `AIManager`, `Character`, камера-угол для ИИ |
| `renderer_sf_Win32.dll` / `d3d_sf_Win32.dll` | рендер, View |
| `physics_sf_Win32.dll` | Havok, `CharacterController` |
| `app_sf_Win32.dll` | UI, `Gamepad`, `UserCamera` |

В exe остаётся путь PDB:
`w:\aw1\branches\AW1_PC\code\main\remedy\game\exe\Game_sf_Win32.pdb`.
Символы движковых DLL экспортированы, у exe есть RTTI и строки свойств.

Быстрый разбор PE:

```python
import pefile
pe = pefile.PE("AlanWake.exe")
print(hex(pe.OPTIONAL_HEADER.ImageBase), pe.FILE_HEADER.Machine)
for s in pe.sections:
    print(s.Name, hex(s.VirtualAddress), hex(s.PointerToRawData))
```

## 3. Найти камеру

1. Ищите строки `Camera:High Pos`, `Camera:Mid Pos`, `Camera:Low Pos`,
   `Camera:Angle`, `Camera:Catch`.
2. Ищите RTTI-имена `.?AVTailCamera@@`, `.?AVBasePlayerCamera@@`,
   `.?AVPlayerCamera@@`.
3. Для класса найдите TypeDescriptor → CompleteObjectLocator → vtable.
4. `TailCamera` vtable в этом билде: `0x635B44`.
5. Объект камеры ищется в памяти процесса по dword `0x635B44`; активный
   экземпляр — тот, у которого `+0x28` совпадает с позицией камеры из
   `AIManager`.

Ключевые адреса (этот билд):

| Что | Адрес/смещение |
|---|---|
| `TailCamera` vtable | `0x635B44` |
| Позиция камеры | `TailCamera + 0x28` |
| Yaw/offset | `TailCamera + 0x128` |
| High/Mid/Low Pos | `TailCamera + 0x134/+0x140/+0x14C` |
| High Pos глобалы | `0x6C15C0/0x6C15C4/0x6C15C8` |
| Mid Pos глобалы | `0x6C1680/0x6C1684/0x6C1688` |
| Low Pos глобалы | `0x6C1740/0x6C1744/0x6C1748` |
| `AIManager` instance | `ai_sf_Win32.dll + 0x903E0` |
| AI camera pos | `AIManager + 0x28` |
| AI camera angle | `AIManager + 0x440` |
| CameraSet apply | `0x443370` |
| globals → object | `0x443794`, `0x443C94` |
| camera update | `0x444930` |

Проверка на живой игре:

- откройте процесс, прочитайте указатель `AIManager`;
- найдите `TailCamera` по vtable;
- сравните `TailCamera+0x28` с `AIManager+0x28`;
- запишите тестовое значение в `+0x134/+0x140/+0x14C` и в глобалы;
- убедитесь, что камера смещается. Игра сбрасывает значение после прицела/
  загрузки, поэтому для теста пишите его повторно.

## 4. Найти код обновления и инициализации

Ищите в `.text` ссылки на глобалы `0x6C15C0`, `0x6C1680`, `0x6C1740`
(маленький endian dword). В этом билде:

- update (`0x444930`) читает их каждый кадр:
  - `0x444CCC` — High x;
  - `0x444D2D` — Mid x;
  - `0x444D96` — Low x;
- init-функции копируют глобалы в объект:
  - `0x4437C8`, `0x4437EB`, `0x44380E` — вариант 1;
  - `0x443CC2`, `0x443CE5`, `0x443D08` — вариант 2.

Проверка в x32dbg: breakpoint на чтении/записи `TailCamera+0x134` или на
`0x444CCC`; на ходу видно, как цель `X` подмешивается к текущему значению.

Для `distance` повторите то же для z-глобалов
`0x6C15C8/0x6C1688/0x6C1748` и пишите `-distance`. Готовые адреса — в
`tools/aw_patch_defs.py`.

## 5. Почему патчить update, а не CameraSet

`CameraSet` задаёт глобал `Pos.x`, но при прицеливании игра сама меняет
векторы `High/Mid/Low`. Если патчить только CameraSet/init, значение снова
сбросится. Патч **update-чтений** задаёт цель `X` каждый кадр и держит
выбранное значение во всех режимах. Init-сайты дополнительно ставят его сразу
в объект при загрузке.

## 6. Статический патч

`<bits> = struct.pack('<f', pos_x)`. Для `0.60` — `9A 99 19 3F`.

| Назначение | VA | File offset | Было | Стало |
|---|---|---|---|---|
| Update High x | `0x444CCC` | `0x440CC` | `8B 15 C0 15 6C 00` | `BA <bits> 90` |
| Update Mid x | `0x444D2D` | `0x4412D` | `8B 0D 80 16 6C 00` | `B9 <bits> 90` |
| Update Low x | `0x444D96` | `0x44196` | `8B 0D 40 17 6C 00` | `B9 <bits> 90` |
| Init v1 High x | `0x4437C8` | `0x42BC8` | `A1 C0 15 6C 00` | `B8 <bits>` |
| Init v1 Mid x | `0x4437EB` | `0x42BEB` | `A1 80 16 6C 00` | `B8 <bits>` |
| Init v1 Low x | `0x44380E` | `0x42C0E` | `A1 40 17 6C 00` | `B8 <bits>` |
| Init v2 High x | `0x443CC2` | `0x430C2` | `8B 15 C0 15 6C 00` | `BA <bits> 90` |
| Init v2 Mid x | `0x443CE5` | `0x430E5` | `8B 15 80 16 6C 00` | `BA <bits> 90` |
| Init v2 Low x | `0x443D08` | `0x43108` | `8B 15 40 17 6C 00` | `BA <bits> 90` |

Почему длины совпадают:

- `8B 15/0D <imm32>` (6 байт) → `BA/B9 <bits> 90` (6 байт);
- `A1 <imm32>` (5 байт) → `B8 <bits>` (5 байт).

Код-кейв не нужен. Патчер проверяет оригинальные байты и SHA-256, пишет
`<bits>`, умеет обновлять значение на уже пропатченном exe и откатываться из
`.bak`.

## 7. Валидация

1. Бег по прямой, двери, узкие места.
2. Прицел (RMB), фонарь, пистолет.
3. Смена плеча (Tab).
4. Камера у стен/в углах.
5. Катсцены и скриптовые камеры.
6. Транспорт, DLC, загрузка сейва.
7. 16:9 / 21:9, 30/60/200 FPS.
8. Без утилиты (запечённое значение) и с утилитой (hot-reload).

## 8. Провалившийся путь: `Camera:Angle`

| Параметр | Адрес |
|---|---|
| property object | `0x6C13D8` |
| value | `0x6C1470` |
| default | `7.0°` |
| CameraSet write | `0x443426` |
| update read | `0x444C76` |

Обнуление `Camera:Angle` не убрало боковой сдвиг: в уровне он уже был `0`.
Запись `45°` крутит камеру, но это не `Pos.x`. Не повторяйте эту ошибку без
живого теста.

## 9. Утилита vs патч

| | Утилита | Патч exe |
|---|---|---|
| Файлы игры | не меняет | меняет |
| Процесс | нужен | не нужен |
| Значение | INI + hot-reload | запечено из INI |
| Откат | закрыть | `.bak` / `--revert` |
| Steam verify | не влияет | откатывает |

## 10. Чек-лист для ИИ

Попросите ИИ:

1. Проверить SHA-256 и размер exe; зафиксировать билд.
2. Разобрать PE: ImageBase, секции, импорты, PDB-путь.
3. Найти строки `Camera:High/Mid/Low Pos`, RTTI `TailCamera`, vtable.
4. Найти активный объект камеры в памяти; проверить `+0x28` против
   `AIManager+0x28`.
5. Сделать live-тест записи `Pos.x`; подтвердить эффект.
6. Найти xref-ы к глобалам `0x6C15C0/0x6C1680/0x6C1740`; разобрать update/init.
7. Заменить чтения `X` на immediate float; проверить длины инструкций.
8. Собрать патчер с проверкой оригинального хэша, `.bak`, `--revert`.
9. Прогнать валидацию из раздела 7.
10. Задокументировать адреса, байты, хэши и результаты тестов.

Если адреса не совпадают — не патчить вслепую; искать заново по строкам,
RTTI, xref-ам и живым тестам.
