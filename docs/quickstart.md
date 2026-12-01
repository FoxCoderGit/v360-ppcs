# Runtime и использование

Офлайн-модули работают на Python 3.10+. Нативный транспорт проверялся на
Linux x86-64 с QEMU user-mode и Android ARM64/Bionic; Windows transport не проверен.

## Подготовка runtime

1. Из своего APK получите `lib/arm64-v8a/libPPCS_API.so` (APK может содержать split).
2. Подготовьте совместимые Android ARM64 `system/bin/linker64` и библиотеки
   `system/lib64`, включая libc/libdl и зависимости SDK. Это Android-файлы,
   Linux glibc вместо них не подходит. Версии должны быть совместимы между собой.
3. Установите QEMU user и GNU binutils для aarch64. Нужен `qemu-aarch64`
   и команды `aarch64-linux-gnu-as`, `aarch64-linux-gnu-ld`.
4. В runtime `/opt/v360/runtime` создайте `android/system/bin`,
   `android/system/lib64`, `tools/usr/bin`. Поместите туда Android-компоненты,
   библиотеку SDK и исполняемый `tools/usr/bin/qemu-aarch64` (или симлинк).
   Для soname `ld-android.so` может понадобиться копия своего linker64 в lib64.

Сборка нашего моста из корня репозитория (свои Android-библиотеки уже на месте):

```bash
cd /opt/v360/runtime
aarch64-linux-gnu-as -o bridge.o /path/to/v360-ppcs/v360_client/ppcs_bridge.S
aarch64-linux-gnu-ld -pie -e _start --dynamic-linker /system/bin/linker64   --allow-shlib-undefined -z max-page-size=4096 -o bridge bridge.o   -Landroid/system/lib64 --no-as-needed -lc -ldl
```

Если нужен liblog, исходник заглушки есть в `android_log_stub.S`.
Соберите его через as, затем `ld -shared -soname liblog.so`, поместите результат
в android/system/lib64. Заглушка отключает Android-логирование и не заменяет
остальные зависимости. Ошибки загрузки разбирайте через список NEEDED
собственных библиотек; универсального готового Android runtime здесь нет.

## Минимальный live-клиент

Создайте вне репозитория JSON с полями did, password, user_id,
initialize_profile, device_profile. Значения получите для своей камеры из
аккаунта и своего APK. Ограничьте права: `chmod 600 /private/camera.json`.

```python
import json
import threading
from pathlib import Path
from v360_client.live import LiveSession, watch
from v360_client.native import PPCSBridge

config = json.loads(Path('/private/camera.json').read_text())
stop = threading.Event()

def session_factory():
    return LiveSession(**config,
        bridge_factory=lambda: PPCSBridge('/opt/v360/runtime'))

def on_frame(frame):
    # Передайте frame.payload собственному декодеру/мультиплексору.
    print(frame.kind, len(frame.payload))

try:
    watch(session_factory, stop, on_frame,
          lambda state, detail: print(state, detail))
except KeyboardInterrupt:
    stop.set()
```

Конфигурация должна содержать только названные аргументы LiveSession.
Сначала закройте прямой просмотр своей камеры в приложении, если оно
конкурирует с серверным сеансом. Не включайте постоянную запись до решения
временных меток и проверки реального переподключения.
