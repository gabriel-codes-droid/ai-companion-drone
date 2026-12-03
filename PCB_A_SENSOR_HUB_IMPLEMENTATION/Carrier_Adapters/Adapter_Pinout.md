# Pololu VL53L8CX carrier 3419 — verified electrical connector pinout

## 9-pin connector
1. CORE/IOVDD (1.8 V output)
2. AVDD (3.3 V output)
3. VIN (3.2–5.5 V input)
4. SDA
5. SCL
6. MISO
7. NCS
8. INT
9. GND

## 4-pin connector
1. SPI_I2C_N (drive low for I²C)
2. LPn (active-low disable; leave open to use carrier pull-up)
3. SYNC
4. GND

## Adapter mapping status
The signal names and connector pin numbers above are taken from Pololu's official schematic for item 3419. The official mechanical drawing and DXF establish board outline, mounting-hole locations and the 13 connector-hole pattern, but the released files available in this package do not provide an unambiguous numbered pad-coordinate table linking those physical holes to connector pins.

**Do not assign the 13 through-holes to nets by visual guess.** The exact missing evidence is one of:
- Pololu's original PCB CAD source containing the numbered connector pad coordinates; or
- a clear, correctly oriented underside photograph of the exact 3419 carrier with each labeled pad center visible and correlated to the dimension drawing; or
- continuity measurements from every through-hole to the corresponding labeled connector signal.

Until one of those is obtained, all six adapter boards remain mechanical placeholders and must not be manufactured.
