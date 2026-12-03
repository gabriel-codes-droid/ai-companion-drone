# AI Companion Drone

A spherical indoor AI helper drone: a 200 mm two-part 3D-printed shell with a face screen, folding arms that tuck into side pockets, a 360° camera underneath, and six VL53L8CX time-of-flight sensors for obstacle detection, managed by the custom **PCB-A sensor hub**.

> Status: design stage. Nothing has been printed, fabricated or powered yet. Fits and tolerances come from the model and standard FDM / PCB practice.

## Pictures

### 3D model

| Flying | Folded for storage |
|---|---|
| ![Drone flying, isometric](PCB_A_SENSOR_HUB_IMPLEMENTATION/PCB_A/KiCad_Project/Drone_Model/screenshots/CAD_views/01_flight_isometric_front_right.png) | ![Drone folded](PCB_A_SENSOR_HUB_IMPLEMENTATION/PCB_A/KiCad_Project/Drone_Model/screenshots/CAD_views/10_folded_isometric.png) |
| ![Cutaway: decks and electronics inside](PCB_A_SENSOR_HUB_IMPLEMENTATION/PCB_A/KiCad_Project/Drone_Model/screenshots/CAD_views/13_cutaway_upper_hatch_removed.png) | ![Every printed part laid out](PCB_A_SENSOR_HUB_IMPLEMENTATION/PCB_A/KiCad_Project/Drone_Model/screenshots/CAD_views/15_exploded_all_parts_isometric.png) |

Folding arm hinge: locked, unlocked, folding, folded.

| | |
|---|---|
| ![Hinge locked](PCB_A_SENSOR_HUB_IMPLEMENTATION/PCB_A/KiCad_Project/Drone_Model/screenshots/08_hinge_1_locked_sleeve_on.png) | ![Sleeve slid out](PCB_A_SENSOR_HUB_IMPLEMENTATION/PCB_A/KiCad_Project/Drone_Model/screenshots/09_hinge_2_sleeve_slid_out_unlocked.png) |
| ![Folding](PCB_A_SENSOR_HUB_IMPLEMENTATION/PCB_A/KiCad_Project/Drone_Model/screenshots/10_hinge_3_folding_45deg.png) | ![Folded](PCB_A_SENSOR_HUB_IMPLEMENTATION/PCB_A/KiCad_Project/Drone_Model/screenshots/11_hinge_4_folded_90deg.png) |

### PCB-A sensor hub

| 3D render (top) | Layout (copper + silkscreen) |
|---|---|
| ![PCB-A 3D render](docs/images/pcb_3d_top.png) | ![PCB-A layout](docs/images/pcb_layout.svg) |

### Schematic

![PCB-A schematic](docs/images/schematic.svg)

## Repository map

| Path | What it is |
|---|---|
| `PCB_A_SENSOR_HUB_IMPLEMENTATION/` | The sensor-hub electronics |
| `.../PCB_A/KiCad_Project/` | KiCad 10 project for PCB-A (TCA9548A I²C mux, 6 sensor channels, 5 V sensor power, 3.3 V logic), Gerbers, drill files, DRC/ERC reports |
| `.../PCB_A/BOM`, `Electrical_Design`, `Manufacturing`, `Verification` | Bill of materials, design notes, fab outputs, check reports |
| `.../Carrier_Adapters/` | Sensor-side adapter boards for the Pololu 3419 carriers, and their pinout |
| `PCB_A_KiCad_Footprints_A1_1/` | Custom KiCad footprint library used by PCB-A |
| `.../KiCad_Project/Drone_Model/` | The drone body |
| `.../Drone_Model/AI_Helper_Drone_v2_print.blend` | Blender model: assembled drone, folded state and the full exploded print layout |
| `.../Drone_Model/STL_print_parts/` | One STL per printed part, quantity in the file name |
| `.../Drone_Model/CAD/` | Dimensioned drawings (PDF), STEP files, 2D DXF outlines, FreeCAD script for editable solids |
| `.../Drone_Model/screenshots/` | Renders, CAD views and drawing images |
| `.../KiCad_Project/build_drone.py` | Script that rebuilds the whole drone model from its dimensions |
| `.../KiCad_Project/journal_shots.py`, `cad_views.py` | Scripts that render the screenshots |
| `bom.csv` | Bill of materials: every part and tool with price, store and link (total $688.74) |
| `AI_Companion_Drone_parts_and_prices.csv` | Every part and tool with a budget pick, price (USD) and where to buy; total about $607 |
| `CHANGELOG.md` | Change history |

## Drone at a glance

- Shell Ø200 mm, 1.8 mm wall, upper and lower hatch joined by 3 dowels, 2 magnetic tab locks (Lock A) and 2 flip-clip locks (Lock B) with snap fingers.
- Four two-piece arms on the diagonals. Each folds **down** on an M3 bolt hinge, is held straight by a hard stop (thrust pushes into it) and a sliding lock sleeve with a snap detent.
- 2207-class motors on 5 in low-pitch folding props, prop guards, detachable landing stands.
- Two internal decks: flight controller and PCB-A on Deck 1, battery and compute board on Deck 2.
- Estimated take-off mass about 1.06 kg.

## Rebuilding the model

1. Open Blender 5.x, then in the Scripting tab run `journal_shots.py` (rebuilds everything, exports STLs, saves the .blend, renders screenshots).
2. For editable CAD solids, install FreeCAD and run `Drone_Model/CAD/AI_Helper_Drone_v2_FreeCAD.FCMacro`.

The scripts use absolute Windows paths at the top; change them if you move the folder.

## Hardware

Standard M2 / M2.5 / M3 screws, M3 heat-set inserts, 6 x 2 mm magnets, 1.75 mm filament pins. The full list with hole sizes is on sheet 11 of the drawings and in the assembly guide.
