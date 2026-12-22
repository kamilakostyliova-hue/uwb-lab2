"""Package the API for either the SAM or console-inline Lambda handler."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(__file__).resolve().parent
with ZipFile(root / 'api.zip', 'w', ZIP_DEFLATED) as archive:
    def add_file(name, content):
        entry = ZipInfo(name)
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        entry.compress_type = ZIP_DEFLATED
        archive.writestr(entry, content)

    for source in sorted((root / 'app').glob('*.py')):
        add_file(source.relative_to(root).as_posix(), source.read_bytes())
    add_file('index.py', 'from app.aws import api_handler, worker_handler\n')
print('Created api.zip')
