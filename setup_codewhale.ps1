# ==============================================================================
# setup_codewhale.ps1
# 一键执行：把 graphify + plantodo 合并到 D:\Codewhale
# 在 PowerShell 里运行：  ./setup_codewhale.ps1
# ==============================================================================

Write-Host "=== Step 1: Copy graphify (研究资产) -> D:\Codewhale ===" -ForegroundColor Cyan

# 复制 graphify 的完整目录（排除 node_modules / .git / __pycache__）
robocopy D:\graphify D:\Codewhale /E /XD node_modules .git __pycache__ .obsidian "-p" graphify-out opencode qw stu

Write-Host "`n=== Step 2: Overlay plantodo 的 research_os/db/ + analysis/ ===" -ForegroundColor Cyan

# plantodo 有 db/ 和 analysis/，graphify 的 research_os 没有
robocopy D:\plantodo\research_os\db D:\Codewhale\research_os\db /E
robocopy D:\plantodo\research_os\analysis D:\Codewhale\research_os\analysis /E

# 用 plantodo 的 pipeline（815 行版，更完整）覆盖 graphify 的（531 行版）
robocopy D:\plantodo\research_os\pipeline D:\Codewhale\research_os\pipeline *.py
robocopy D:\plantodo\research_os\generators D:\Codewhale\research_os\generators *.py
robocopy D:\plantodo\research_os\validators D:\Codewhale\research_os\validators *.py

Write-Host "`n=== Step 3: Overlay plantodo 的 ontology/ (如有差异) ===" -ForegroundColor Cyan
robocopy D:\plantodo\ontology D:\Codewhale\ontology /E /XX

Write-Host "`n=== Done! ===" -ForegroundColor Green
Write-Host "Codewhale merged successfully at D:\Codewhale"
Write-Host "`n请检查："
Write-Host "  Get-ChildItem D:\Codewhale -Directory"
Write-Host "  Get-ChildItem D:\Codewhale\research_os -Directory"

# 统计
$total = (Get-ChildItem D:\Codewhale -Recurse -File).Count
$dirs = (Get-ChildItem D:\Codewhale -Recurse -Directory).Count
Write-Host "`n文件总数: $total"
Write-Host "目录总数: $dirs"
