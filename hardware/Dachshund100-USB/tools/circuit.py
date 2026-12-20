"""Dachshund100 USB-C daughterboard: parts and nets.

USB-C receptacle -> 2 A PTC fuse -> 8-pin JST-SH cable to the mainboard (pin n here = pin n there):
1-2 VBUS, 3 D-, 4 D+, 5 CC1, 6 CC2, 7-8 GND. The 5.1k Rd resistors on CC1/CC2 make the board a sink; the mainboard
reads the CC voltages to learn how much current the port offers (default, 1.5 A or 3 A).
"""
POWER = {'GND', 'VBUS', 'VBUS_IN'}

def part(ref, lib, pins, value=None, fp=None, **f):
    d = dict(ref=ref, lib=lib, pins=pins, value=value, fp=fp); d.update(f); return d

def parts():
    usb = {'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND', 'SH': 'GND',
           'A4': 'VBUS_IN', 'A9': 'VBUS_IN', 'B4': 'VBUS_IN', 'B9': 'VBUS_IN',
           'A5': 'CC1', 'B5': 'CC2', 'A6': 'USB_DP', 'B6': 'USB_DP', 'A7': 'USB_DN', 'B7': 'USB_DN', 'A8': None, 'B8': None}
    P = [
        part('J1', 'Connector:USB_C_Receptacle_USB2.0_16P', usb, 'TYPE-C-31-M-12',
             'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', LCSC='C165948', MPN='HRO TYPE-C-31-M-12'),
        part('F1', 'Device:Polyfuse_Small', {'1': 'VBUS_IN', '2': 'VBUS'}, '2A hold',
             'Fuse:Fuse_1206_3216Metric', LCSC='C20988', MPN='SMD1206P200TF'),
        # flow-through: D- on I/O1 (pins 1/6), D+ on I/O2 (pins 3/4)
        part('U1', 'Power_Protection:USBLC6-2SC6', {'1': 'USB_DN', '6': 'USB_DN', '3': 'USB_DP', '4': 'USB_DP',
             '2': 'GND', '5': 'VBUS'}, 'USBLC6-2SC6', 'Package_TO_SOT_SMD:SOT-23-6', LCSC='C7519', MPN='ST USBLC6-2SC6'),
        part('R1', 'Device:R_Small', {'1': 'CC1', '2': 'GND'}, '5.1k', 'Resistor_SMD:R_0402_1005Metric',
             LCSC='C25905', MPN='UNI-ROYAL 0402WGF5101TCE'),
        part('R2', 'Device:R_Small', {'1': 'CC2', '2': 'GND'}, '5.1k', 'Resistor_SMD:R_0402_1005Metric',
             LCSC='C25905', MPN='UNI-ROYAL 0402WGF5101TCE'),
        part('C1', 'Device:C_Small', {'1': 'VBUS', '2': 'GND'}, '100nF', 'Capacitor_SMD:C_0402_1005Metric',
             LCSC='C1525', MPN='Samsung CL05B104KO5NNNC'),
        part('J2', 'Connector_Generic_MountingPin:Conn_01x08_MountingPin',
             {'1': 'VBUS', '2': 'VBUS', '3': 'USB_DN', '4': 'USB_DP', '5': 'CC1', '6': 'CC2', '7': 'GND', '8': 'GND', 'MP': 'GND'},
             'SM08B-SRSS-TB', 'Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal',
             LCSC='C160407', MPN='JST SM08B-SRSS-TB(LF)(SN)'),
    ]
    for i in range(4):
        P.append(part('H%d' % (i + 1), 'Mechanical:MountingHole', {}, 'M2', 'MountingHole:MountingHole_2.2mm_M2', bom=False))
    return P
