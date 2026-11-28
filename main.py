import os
from pathlib import Path
import shutil


def main():
    source = Path(__file__).resolve().with_name('entry.png')
    payload = source.read_bytes()
    output_directory = Path(os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output')
    output_directory.mkdir(parents=True, exist_ok=True)
    for stale_path in output_directory.iterdir():
        if stale_path.is_dir() and not stale_path.is_symlink():
            shutil.rmtree(stale_path)
        else:
            stale_path.unlink()
    (output_directory / 'entry.png').write_bytes(payload)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
