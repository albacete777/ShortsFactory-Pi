import platform
from pathlib import Path

def read_ram_gib():
    with open("/proc/meminfo", encoding="utf-8") as f:
        for line in f:
            if line.startswith("MemTotal:"):
                return round(int(line.split()[1]) / 1024 / 1024, 1)
    return None

def read_model():
    p = Path("/proc/device-tree/model")
    if p.exists():
        return p.read_bytes().replace(b"\x00", b"").decode("utf-8", "replace")
    return platform.machine()

def main():
    ram = read_ram_gib()
    profile = "16gb" if ram and ram >= 13 else "8gb"
    model = "llama3.2:3b" if profile == "16gb" else "llama3.2:1b"
    print("ShortsFactory-Pi - hardware")
    print(f"Modelo: {read_model()}")
    print(f"Arquitectura: {platform.machine()}")
    print(f"RAM total: {ram} GiB")
    print(f"Perfil: {profile}")
    print(f"Modelo Ollama sugerido: {model}")
    if platform.machine() != "aarch64":
        print("AVISO: arquitectura distinta de ARM64.")

if __name__ == "__main__":
    main()
