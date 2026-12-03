# Exports the PCB and schematic pictures with KiCad, then commits and pushes everything.
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
$cli = "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
if (-not (Test-Path $cli)) { $cli = (Get-ChildItem "C:\Program Files\KiCad\*\bin\kicad-cli.exe" -ErrorAction SilentlyContinue | Select-Object -Last 1).FullName }
$proj = "PCB_A_SENSOR_HUB_IMPLEMENTATION\PCB_A\KiCad_Project"
$pcb = "$proj\PCB_A_Sensor_Hub.kicad_pcb"; $sch = "$proj\PCB_A_Sensor_Hub.kicad_sch"
$img = "docs\images"; New-Item -ItemType Directory -Force $img | Out-Null
if ($cli) {
    Write-Host "Using $cli" -ForegroundColor Cyan
    & $cli pcb render --output "$img\pcb_3d_top.png" --side top --quality high --width 1600 --height 1100 --background opaque $pcb
    & $cli pcb render --output "$img\pcb_3d_bottom.png" --side bottom --quality high --width 1600 --height 1100 --background opaque $pcb
    & $cli pcb export svg --output "$img\pcb_layout.svg" --layers "F.Cu,B.Cu,F.Silkscreen,Edge.Cuts" --mode-single --exclude-drawing-sheet --page-size-mode 2 $pcb
    if (-not (Test-Path "$img\pcb_layout.svg")) { & $cli pcb export svg --output "$img\pcb_layout.svg" --layers "F.Cu,B.Cu,F.Silkscreen,Edge.Cuts" --exclude-drawing-sheet --page-size-mode 2 $pcb }
    & $cli sch export svg --output "$img" $sch
    $s = Get-ChildItem "$img\PCB_A_Sensor_Hub*.svg" -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($s) { Move-Item -Force $s.FullName "$img\schematic.svg" }
} else { Write-Host "kicad-cli not found - PCB/schematic pictures skipped" -ForegroundColor Red }
Get-ChildItem $img | Select-Object Name, Length | Format-Table
git add -A
git commit -m "README pictures (3D model, PCB, schematic) and bom.csv"
git push
if ($LASTEXITCODE -eq 0) { Write-Host "Pushed." -ForegroundColor Green } else { Write-Host "Push failed - see above." -ForegroundColor Red }
Read-Host "Press Enter to close"
