# Run in Windows PowerShell. Review ERC/DRC reports before manufacturing.
$ErrorActionPreference = 'Continue'
$kicadCli = 'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe'
$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectDir = (Resolve-Path (Join-Path $projectDir '..\KiCad_Project')).Path
$sch = Join-Path $projectDir 'PCB_A_Sensor_Hub.kicad_sch'
$pcb = Join-Path $projectDir 'PCB_A_Sensor_Hub.kicad_pcb'
$out = Join-Path (Split-Path -Parent $projectDir) 'KiCad10_Validation_Output'
New-Item -ItemType Directory -Force -Path $out | Out-Null
if (!(Test-Path $kicadCli)) { throw "KiCad CLI not found at $kicadCli. Set `$kicadCli to your installed KiCad 10 path." }

& $kicadCli version | Out-File (Join-Path $out 'kicad-version.txt')
& $kicadCli sch erc --format report --severity-all --exit-code-violations --output (Join-Path $out 'PCB_A_ERC.rpt') $sch
$ercExit = $LASTEXITCODE
& $kicadCli pcb drc --format report --severity-all --schematic-parity --refill-zones --save-board --exit-code-violations --output (Join-Path $out 'PCB_A_DRC.rpt') $pcb
$drcExit = $LASTEXITCODE
& $kicadCli sch export netlist --format kicadxml --output (Join-Path $out 'PCB_A_netlist.xml') $sch
$netExit = $LASTEXITCODE
"ERC_EXIT=$ercExit`r`nDRC_EXIT=$drcExit`r`nNETLIST_EXIT=$netExit" | Out-File (Join-Path $out 'exit-codes.txt')

if ($ercExit -eq 0 -and $drcExit -eq 0 -and $netExit -eq 0) {
    $fab = Join-Path $out 'Manufacturing'
    $gerb = Join-Path $fab 'Gerbers'
    $drill = Join-Path $fab 'Drill'
    New-Item -ItemType Directory -Force -Path $gerb,$drill | Out-Null
    & $kicadCli pcb export gerbers --layers 'F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts' --check-zones --output $gerb $pcb
    if ($LASTEXITCODE -ne 0) { throw 'Gerber export failed.' }
    & $kicadCli pcb export drill --format excellon --output $drill $pcb
    if ($LASTEXITCODE -ne 0) { throw 'NC drill export failed.' }
    & $kicadCli pcb export step --output (Join-Path $fab 'PCB_A_Sensor_Hub.step') $pcb
    if ($LASTEXITCODE -ne 0) { throw 'STEP export failed.' }
    Write-Host "ERC and DRC passed. Manufacturing outputs are in $fab"
} else {
    Write-Warning "Manufacturing export withheld. Review ERC/DRC reports. ERC=$ercExit DRC=$drcExit NETLIST=$netExit"
}
