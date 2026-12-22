"""Package the API for either the SAM or console-inline Lambda handler."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
with ZipFile(root / 'api.zip', 'w', ZIP_DEFLATED) as archive:
    for source in sorted((root / 'app').glob('*.py')):
        archive.write(source, source.relative_to(root))
    archive.writestr('index.py', 'from app.aws import api_handler, worker_handler\n')
print('Created api.zip')
