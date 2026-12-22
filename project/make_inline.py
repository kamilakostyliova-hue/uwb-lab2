"""Build a CloudFormation console template with inline Lambda code."""
from pathlib import Path
from textwrap import indent

root = Path(__file__).resolve().parent
parts = []
for name in ('version', 'rules', 'core', 'aws'):
    source = (root / 'app' / f'{name}.py').read_text(encoding='utf-8')
    parts.append('\n'.join(line for line in source.splitlines()
                           if not line.startswith('from .')))
code = '\n\n'.join(parts) + '\n'
compile(code, 'index.py', 'exec')
template = (root / 'template.yaml').read_text(encoding='utf-8')
template = template.replace('      CodeUri: .\n', '      InlineCode: |\n' + indent(code, '        '))
template = template.replace('Handler: app.aws.', 'Handler: index.')
output = root / 'build' / 'orders-inline.yaml'
output.parent.mkdir(exist_ok=True)
output.write_text(template, encoding='utf-8')
print(output)
