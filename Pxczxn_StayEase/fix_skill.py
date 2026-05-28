import os, shutil, zipfile, yaml

BASE = r'D:\Codeing\Project\Pxczxn_StayEase'
source = os.path.join(BASE, '需求拆解')
dest_zip = os.path.join(BASE, 'skill-upload.zip')
temp = os.path.join(BASE, '_temp_skill')

# Clean
if os.path.exists(temp):
    shutil.rmtree(temp)
if os.path.exists(dest_zip):
    os.remove(dest_zip)

# Copy everything
shutil.copytree(source, temp)

# Remove .gitattributes
ga = os.path.join(temp, '.gitattributes')
if os.path.exists(ga):
    os.remove(ga)

# Read and fix SKILL.md
skill_path = os.path.join(temp, 'SKILL.md')
with open(skill_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Parse frontmatter
start = content.index('---') + 3
end = content.index('---', start)
fm_text = content[start:end].strip()
fm = yaml.safe_load(fm_text)

# Simplify description - remove ALL quotes inside
desc = fm['description']
desc = desc.replace('“', '').replace('”', '')  # Chinese curly quotes
desc = desc.replace('＂', '')  # Fullwidth quotation mark
desc = desc.replace('"', '')  # ASCII double quotes

# Manually write frontmatter to preserve name-first order
new_fm = f'name: {fm["name"]}\ndescription: {desc}'

# Reconstruct file
rest = content[end + 3:]  # Everything after closing ---
new_content = '---\n' + new_fm + '\n---' + rest

with open(skill_path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(new_content)

print('=== Fixed SKILL.md (first 6 lines) ===')
with open(skill_path, 'r', encoding='utf-8') as f:
    for i, line in enumerate(f):
        if i >= 6:
            break
        print(line.rstrip())

# Create zip - SKILL.md at root
with zipfile.ZipFile(dest_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(temp):
        dirs[:] = [d for d in dirs if not d.startswith('.git')]
        for fn in files:
            if fn.startswith('.git'):
                continue
            full = os.path.join(root, fn)
            arcname = os.path.relpath(full, temp)
            zf.write(full, arcname)

# Cleanup
shutil.rmtree(temp)

# Verify
print('\n=== Zip contents ===')
with zipfile.ZipFile(dest_zip, 'r') as zf:
    for name in zf.namelist():
        print(f'  {name}')

print(f'\nCreated: {dest_zip}')
print(f'Size: {os.path.getsize(dest_zip)} bytes')
