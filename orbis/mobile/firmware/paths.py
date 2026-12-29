# Avoid embedding absolute user profile paths in assertion messages.
from pathlib import Path
Import("env")
root = Path(env.PioPlatform().get_package_dir("framework-arduinoespressif32"))
env.Append(CCFLAGS=["-fmacro-prefix-map=" + root.as_posix() + "=arduino"])
