# Run from the KiCad_Project folder:  powershell -ExecutionPolicy Bypass -File .\Export_Fab_Files.ps1
$ErrorActionPreference = "Stop"
$cli = "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
$pcb = "PCB_A_Sensor_Hub.kicad_pcb"
$sch = "PCB_A_Sensor_Hub.kicad_sch"
$out = "..\Manufacturing"
New-Item -ItemType Directory -Force "$out\Gerbers","$out\Drill","$out\STEP","..\BOM" | Out-Null

# 1. Re-run DRC first; stop if the board is not clean
& $cli pcb drc --schematic-parity --severity-all --output "..\Verification\DRC_final.rpt" $pcb

# 2. Gerbers (2-layer)
& $cli pcb export gerbers --output "$out\Gerbers" `
  --layers "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" `
  --subtract-soldermask $pcb

# 3. Drill (Excellon, PTH/NPTH separate, plus drill map)
& $cli pcb export drill --output "$out\Drill\" --format excellon --excellon-separate-th `
  --generate-map --map-format gerberx2 $pcb

# 4. (the .gbrjob job file is written alongside the Gerbers automatically)
# 5. STEP model and BOM
& $cli pcb export step --output "$out\STEP\PCB_A_Sensor_Hub.step" --subst-models $pcb
& $cli sch export bom --output "..\BOM\PCB_A_BOM_kicad.csv" $sch

Get-ChildItem -Recurse $out | Select-Object FullName, Length
