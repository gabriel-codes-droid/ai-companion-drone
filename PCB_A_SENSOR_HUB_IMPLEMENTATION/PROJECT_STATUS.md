# PCB-A six-sensor hub — updated implementation source A1.1

## Work completed in this continuation
- Continued from the existing PCB-A project; retained its existing board layout and project identity.
- Replaced the schematic placeholder with a full connected KiCad schematic: TCA9548A, six pairs of carrier connectors, host connector, 5V input, fuse, reverse-polarity diode, pull-ups, reset pull-up and decoupling/bulk capacitors.
- Added a project symbol library and matched all 23 schematic references and footprint fields against the 23 electrical PCB footprints.
- Routed R1 HOST_SDA and R2 HOST_SCL pull-up connections into the upstream I²C nets.
- Routed R3 RESET_N pull-up into the reset net.
- Connected J14 +5V_RAW input to F1 input.
- Rebuilt the pad-level netlist CSV for all 126 electrical pads.
- Static geometric connectivity check reports one component for every named net, with copper-zone polygons treated as conductive regions.

## PCB-A architecture
- Existing 100 × 100 mm, two-layer board; four M3 mounting holes.
- TCA9548A TSSOP-24, address 0x70 (A0/A1/A2 grounded); channels 0–5 active; channels 6–7 intentionally unused.
- Six 9-position + six 4-position JST-GH carrier ports; one 6-position host connector; 2-position 5V input.
- Power: +5V_RAW → 2A hold PTC fuse → SS34 Schottky → +5V_SENSOR plane.
- Host I²C pull-ups 4.7k to +3V3_LOGIC; reset pull-up 10k to +3V3_LOGIC.
- Pololu carrier external I/O is pulled to VIN; TCA9548A provides the intended 3.3V/5V bus translation. The TCA9548A is powered from +3V3_LOGIC.
- Per carrier 9-way pin assignment: 1 CORE/IOVDD NC, 2 AVDD NC, 3 VIN, 4 SDA, 5 SCL, 6 MISO NC, 7 NCS NC, 8 INT NC, 9 GND.
- Per carrier 4-way pin assignment: 1 SPI_I2C_N to GND, 2 LPn open, 3 SYNC NC, 4 GND.
- Host J13: 1 GND, 2 +3V3_LOGIC, 3 HOST_SDA, 4 HOST_SCL, 5 RESET_N, 6 NC.
- Power J14: 1 +5V_RAW, 2 GND.

## Validation state
- Static S-expression parsing and component/footprint reference comparison: passed in the working environment.
- Static geometry-based connectivity: all named nets one connected component when zone polygons are assumed conductive.
- KiCad 10 native schematic load: NOT RUN here.
- KiCad ERC: NOT RUN here.
- KiCad DRC/schematic parity: NOT RUN here.
- Native zone refill and visual inspection: NOT RUN here.
- Gerbers/NC drill/Gerber job/STEP: NOT generated because native KiCad DRC has not passed.

## Remaining blockers
- Run the included KiCad 10 PowerShell validation script. Actual ERC/DRC, zone refill and 3D validation remain unverified until run on a machine with KiCad 10.
- Verify JST-GH and power connector land patterns against current manufacturer drawings before fabrication.
- Verify the bulk capacitor land pattern and thermal/ripple requirements.
- Carrier adapter boards remain mechanical-only. The Pololu official schematic establishes the signal names and connector pin numbers; the mechanical drawing/DXF drill pattern available in the project does not establish which numbered signal pin maps to each of the 13 physical through-holes. Do not fabricate adapters until manufacturer CAD with pad numbers or a verified continuity/photo mapping is obtained.

**Status: updated editable engineering source; not a fabrication release.**


## 2026-12-01 follow-up
- Set the PCB-A `/+5V_SENSOR` B.Cu zone to always remove isolated copper islands (`island_removal_mode 0`). Native zone refill and DRC must be rerun in KiCad 10 to confirm the eight warnings clear and all six VIN connections remain intact.
- ERC off-grid warnings remain unmodified pending native schematic-editor alignment; they are non-error warnings and must not be “fixed” by guessing symbol/wire coordinates.
