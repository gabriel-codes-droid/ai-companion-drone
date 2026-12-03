# Six-sensor VL53L8CX hub — updated KiCad engineering source A1.1

This revision continues the supplied PCB-A project and now includes a populated, connected KiCad schematic, the matching PCB source, a project symbol library, a complete 126-pad netlist CSV, updated routing, and a KiCad 10 validation/export script.

## Open PCB-A
Open `PCB_A/KiCad_Project/PCB_A_Sensor_Hub.kicad_pro` in KiCad 10. The schematic is `PCB_A_Sensor_Hub.kicad_sch`; the board is `PCB_A_Sensor_Hub.kicad_pcb`.

## PCB-A status
- 23 schematic electrical components match the 23 electrical PCB footprints.
- Six TCA9548A downstream channels (0–5) map to the six sensor connector pairs; channels 6–7 are intentionally unused.
- Host SDA/SCL pull-ups, reset pull-up, host connector, power input, fuse, reverse-polarity diode, decoupling and bulk capacitance are represented.
- Static geometry analysis finds one connected component per named net, treating the declared copper zones as conductive. Estimated minimum different-net copper gap is 0.154 mm against a 0.15 mm project clearance rule.
- KiCad 10 native load/ERC/DRC/zone refill have NOT been run in this environment. Run `PCB_A/Verification/Run_KiCad10_Validation_and_Export.ps1` on Windows. The script withholds manufacturing exports unless ERC, DRC and netlist export all succeed.

## Sensor adapters
Six adapter project copies are present but remain mechanical-only. Pololu product 3419's schematic establishes the connector signal numbering; the mechanical drawing/drill guide does not provide an authoritative pad-number-to-hole-coordinate map in the downloadable source. Do not fabricate the adapters until this physical map is verified against Pololu CAD or a labeled carrier/continuity test.

## Manufacturing
No Gerbers, NC drill files, Gerber job files or STEP files are included. They are intentionally withheld until KiCad 10 native validation passes and connector land patterns are confirmed. This archive is an updated editable engineering source, not a fabrication release.
