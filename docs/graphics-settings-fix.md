[Русский](graphics-settings-fix.md) | [English](graphics-settings-fix.en.md)

# Alan Wake — план исправления низкого качества и предупреждения о производительности

## Кратко

Оборудование: ноутбук с дискретной NVIDIA и встроенной Intel Iris Xe, 16 ГБ RAM.
Игра 2010 года (32-битная, Steam, appid 108710).
Проблема не в нехватке мощности, а в автоопределении видеокарты и в поведении
движка на гибридной графике.

## Диагностика

- В системе активны два GPU: дискретная NVIDIA и встроенная Intel Iris Xe.
- В реестре отсутствует привязка игры к дискретной видеокарте:
  ветки `HKCU\Software\Microsoft\DirectX\UserGpuPreferences` нет. Старый D3D9-движок
  на ноутбуках с Optimus по умолчанию часто запускается на встроенном Intel Iris Xe.
- Игра сама выбирает стартовое качество по замеру производительности. В `AlanWake.exe`
  есть строки `Intro video performance: %i`, `Initial settings: LOW/MEDIUM/HIGH %d` и
  `LOW_PERFORMANCE_WARNING`. На слабом GPU замер даёт низкий результат, поэтому
  показывается предупреждение и выставляется низкий пресет.
- Движок учитывает объём видеопамяти (`Video memory for x86`, `insufficient memory`).
  У Intel Iris Xe доступно около 1 ГБ, у RTX — больше, поэтому качество капится.
- Есть файлы краша: `<Documents>\Remedy\AlanWake\<crash>.dmp`
  — нарушение доступа `0xC0000005` в `rl_sf_Win32.dll+0x19AE0` (чтение адреса `0x78762D0`).
  Два других дампа пустые (заглушки).
- Разрешение корректное: `<Documents>\Remedy\AlanWake\resolution.xml` —
  1920x1080, fullscreen.
- Максимальный пресет в игре — **High** (Ultra нет), плюс меню **Advanced**:
  shadow quality, SSAO, volumetric light, god rays, backdrop, SSAA, FXAA.

## План

1. Привязать `AlanWake.exe` к дискретной NVIDIA на уровне ОС:
   запись `GpuPreference=2;` (High performance) для полного пути
   `<game folder>\AlanWake.exe` в
   `HKCU\Software\Microsoft\DirectX\UserGpuPreferences`.
2. Дополнительно (вручную, если шага 1 не хватит): NVIDIA Control Panel →
   «Управление параметрами 3D» → «Программные настройки» → Alan Wake →
   «Высокопроизводительный процессор NVIDIA».
3. Запустить игру, закрыть предупреждение. Настройки → Графика:
   **Overall Quality = High**, затем **Advanced**: все ползунки на максимум.
4. Если предупреждение или кап остаются — параметры запуска Steam: `-novsync`
   (при необходимости дополнительно `-gpucount=1`). Это реальные опции движка.
5. Если краши повторятся — Steam → «Проверить целостность файлов игры».
   При низком FPS — DXVK (убирает кап кадров, известный фикс для этой игры).
6. В NVIDIA Control Panel анизотропную фильтрацию поставить «Управление приложением»
   (иначе ломается эффект тьмы и мерцают текстуры).

## Риски и откат

- Изменения только в ветке `HKCU`, обратимы: удаление значения или всей ветки
  `UserGpuPreferences` возвращает поведение по умолчанию.
- Файлы конфигурации игры (`config`, `resolution.xml`) не изменяются.

## Отчёт о проделанной работе

Дата: 11.12.2026.

### Что изменено

- Создан ключ реестра `HKCU\Software\Microsoft\DirectX\UserGpuPreferences`.
- Добавлено строковое значение:
  - Имя: `<game folder>\AlanWake.exe`
  - Тип: `REG_SZ`
  - Данные: `GpuPreference=2;` (High performance → дискретная NVIDIA)
- Смысл: игра привязывается к дискретной NVIDIA вместо авто-выбора, который мог
  отдавать рендер встроенной Intel Iris Xe.

Проверка (`reg query`):

```
HKEY_CURRENT_USER\Software\Microsoft\DirectX\UserGpuPreferences
    <game folder>\AlanWake.exe    REG_SZ    GpuPreference=2;
```

### Что не изменялось

- Файлы игры не тронуты: `AlanWake.exe` и все `*_sf_Win32.dll` остались как были.
- `config` и `resolution.xml` не изменялись (`resolution.xml` уже 1920x1080 fullscreen).
- Steam был запущен, поэтому параметры запуска Steam не редактировались — добавляются
  вручную при необходимости.

### Что нужно сделать вручную (GUI / в игре)

1. Полностью закрыть Steam (не только окно) и запустить игру заново — чтобы применилась
   привязка GPU.
2. Убедиться, что игра реально на NVIDIA: при запущенной игре открыть Диспетчер задач,
   найти `AlanWake.exe` на вкладке «Подробности» / «Производительность» и посмотреть,
   на каком GPU (NVIDIA или Intel) идёт нагрузка. Альтернатива — NVIDIA Control Panel.
3. Настройки → Графика: Overall Quality = High; затем Advanced: shadow quality, SSAO,
   volumetric light, god rays, backdrop, SSAA, FXAA — на максимум. Применить.
4. Если предупреждение или кап сохраняются: Steam → Библиотека → Alan Wake →
   Свойства → Общие → Параметры запуска: добавить `-novsync`
   (при необходимости дополнительно `-gpucount=1`).
5. Опционально в NVIDIA Control Panel: «Управление параметрами 3D» → «Программные
   настройки» → Alan Wake → «Высокопроизводительный процессор NVIDIA»; анизотропная
   фильтрация — «Управление приложением».
6. Если игра продолжит крашиться (был `0xC0000005` в `rl_sf_Win32.dll`):
   Steam → Свойства → Установленные файлы → «Проверить целостность файлов игры».
   Старые дампы можно удалить из `<Documents>\Remedy\AlanWake\`.

### Откат изменения

Удалить только значение:

```powershell
Remove-ItemProperty -Path "HKCU:\Software\Microsoft\DirectX\UserGpuPreferences" -Name "<game folder>\AlanWake.exe"
```

Подставьте свой путь к игре вместо `<game folder>`.

Или удалить всю ветку `HKCU\Software\Microsoft\DirectX\UserGpuPreferences`
(если других привязок приложений к GPU нет).

### Статус

- Шаг 1 плана (привязка к дискретной GPU) — выполнено.
- Шаги 2–6 требуют запуска игры или GUI — оставлены инструкцией.
- Итог проверяется после перезапуска игры: если предупреждение ушло и пресет High
  доступен, задача решена.
