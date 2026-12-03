
## Round 3 (after your 2nd DRC run; that run was on the round-1 board, so rounds 2-3 are not yet natively tested)
- Schematic-parity (130 warnings): the schematic produces net names `/GND`, `/+3V3_LOGIC`, `/S0_SDA` ... and `unconnected-(J1-Pin_1-Pad1)` for no-connect pads. The PCB used bare names and no net on those pads. All 20 PCB nets now carry the `/` form and 47 no-connect pads carry their `unconnected-(...)` nets (same names KiCad itself assigns).
- `extra_footprint` H1-H4 (mounting holes are not in the schematic): marked "board only" in the board and in the library footprint.
- `Static_Parity_Check.py` updated to understand `/NET` and `unconnected-(...)` names (still 126/126 pins, 0 errors).
- Still open from that report: one `unconnected_items` between two pieces of the F.Cu GND zone fill (at 1,1). With GND now explicit copper this may disappear; if not, send the new report.


## 2026-12-01 — isolated +5V_SENSOR copper cleanup setting
- Updated the PCB-A B.Cu `/+5V_SENSOR` zone to `island_removal_mode 0` (Always remove isolated islands), preserving its net, outline, clearance, minimum thickness, thermal gap and spoke width. KiCad 10 will remove disconnected floating fragments when the zone is refilled.
- This is a zone-fill setting change, not a native KiCad validation result. Refill the zone and rerun DRC in KiCad 10. Confirm all six sensor VIN pads remain connected after refill.
- The 23 ERC off-grid warnings were not altered: moving schematic symbols/wires without the KiCad editor risks changing connectivity. They are warnings, not ERC errors, but should be cleaned up in KiCad after review.

## Round 4 (built on your ZONE_CLEANUP package)
- Kept your `/+5V_SENSOR` B.Cu `island_removal_mode 0` change.
- Applied the same island-removal setting to the F.Cu `/GND` zone.
- Correction of my earlier note: the GND zone was still using thermal-relief pad connections, not the solid connection my round-2 notes claimed (my edit stopped matching after I renamed the nets to `/GND`). It now uses `connect_pads yes` (solid).
- Not natively re-verified. Re-run the DRC; if the eight remaining items are different from isolated-copper warnings, send the report.

## Round 5 (after native DRC on round 4: 0 errors, 0 unconnected pads, 0 footprint/parity errors, 8 isolated_copper warnings)
- The 8 warnings were isolated fill fragments in the B.Cu `/+5V_SENSOR` pour; `island_removal_mode 0` did not clear them in KiCad 10.
- +5V_SENSOR is fully routed as explicit copper (6 connector VIN vias, D1, C3), so the B.Cu pour carried no required connection. Removed that zone instead of hiding the check. Connectivity with zones ignored is unchanged (all nets connected).
- Trade-off: less B.Cu copper area on the 5V rail. If you want the pour back, re-add it in KiCad (Add filled zone, B.Cu, /+5V_SENSOR) and check the new warnings.
- The F.Cu `/GND` pour is kept; it produced no warnings.
