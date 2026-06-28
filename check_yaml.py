"""验证所有 YAML 文件语法是否合法。"""
import yaml
from pathlib import Path

root = Path("ontology")
yaml_files = list(root.rglob("*.yaml"))
bad = 0
for f in sorted(yaml_files):
    try:
        with open(f, encoding="utf-8") as fh:
            yaml.safe_load(fh)
    except Exception as e:
        print(f"❌ {f.relative_to(root)}: {e}")
        bad += 1

if bad == 0:
    print(f"✅ 全部 {len(yaml_files)} 个 YAML 文件合法")
else:
    print(f"❌ {bad}/{len(yaml_files)} 个文件有问题")
