# Build report bằng latexmk (pdfLaTeX + BibTeX, template IEEEtran). Chạy ở thư mục gốc repo:
#   .\scripts\build_report.ps1          build một lần
#   .\scripts\build_report.ps1 -Watch   tự build lại mỗi khi lưu file .tex
#   .\scripts\build_report.ps1 -Clean   xoá file build
param(
    [switch]$Watch,
    [switch]$Clean
)

$ErrorActionPreference = "Stop"
Push-Location (Join-Path $PSScriptRoot "..\report")
try {
    if ($Clean) {
        latexmk -C main.tex
    }
    elseif ($Watch) {
        latexmk -pvc main.tex
    }
    else {
        latexmk main.tex
        if ($LASTEXITCODE -ne 0) { throw "latexmk lỗi, xem report/build/main.log" }
        Write-Host "Xong: report/build/main.pdf"
    }
}
finally {
    Pop-Location
}
