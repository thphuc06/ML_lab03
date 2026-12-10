# Tái lập bằng CODE GỐC Tip-Adapter (không sửa code). Chủ: TV2.
# Chạy ở thư mục gốc repo, sau khi đã:
#   - git submodule update --init (có third_party/Tip-Adapter ở commit d0e2d6f)
#   - tải OxfordPets theo data/README.md
#   - chép configs gốc vào configs/original/ và sửa root_path (xem configs/original/README.md)
#
#   .\scripts\reproduce\run_original.ps1                        # OxfordPets 16-shot
#   .\scripts\reproduce\run_original.ps1 -Config oxford_pets    # tên file trong configs/original/
#
# Log lưu ở results/logs/original_<config>.log (commit, làm bằng chứng tái lập), rồi đọc thành
# results/runs/*.json bằng: python scripts/reproduce/parse_original_log.py results/logs/original_<config>.log
param(
    [string]$Config = "oxford_pets"
)

$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$ConfigPath = Join-Path $Root "configs\original\$Config.yaml"
$LogDir = Join-Path $Root "results\logs"
New-Item -ItemType Directory -Force $LogDir | Out-Null

if (-not (Test-Path $ConfigPath)) { throw "Chưa có $ConfigPath (xem configs/original/README.md)" }

# main.py của code gốc mở config bằng open() không chỉ định encoding; trên Windows (cp1252) sẽ lỗi
# với comment tiếng Việt trong configs/original/. UTF-8 mode của Python sửa việc này mà không sửa code gốc.
$env:PYTHONUTF8 = "1"

Push-Location (Join-Path $Root "third_party\Tip-Adapter")
try {
    python main.py --config $ConfigPath 2>&1 | Tee-Object -FilePath (Join-Path $LogDir "original_$Config.log")
}
finally {
    Pop-Location
}
