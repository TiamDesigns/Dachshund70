"""Dachshund70 wired mainboard (rev 3.0) netlist source: every part, its fields and what each pin connects to.

gen_sch.py draws this as the schematic (labels on every pin); the board takes its nets from the schematic.
The MCU block is the same RP2350B circuit as rev 2.0 and the Dachshund100, under the spacebar, with the
GPIOs assigned for this 6 x 15 matrix, the encoder (J5) and the Waveshare 2.8" capacitive touch LCD (J4).
USB: J1 is set by USB_CABLE below.
"""
from layout import keys

# 'hub': 6-pin JST-SH to the CH334F hub board (hardware/Dachshund70-Hub J2) or the old USB-C board
#        (1 VBUS, 2 D-, 3 D+, 4 GND, 5-6 not connected).
# 'udb': 4-pin JST-SH to a Unified Daughterboard (1 VBUS, 2 D-, 3 D+, 4 GND).
# 'cc':  8-pin JST-SH to our own USB-C board (1-2 VBUS, 3 D-, 4 D+, 5 CC1, 6 CC2, 7-8 GND); the MCU reads the
#        CC voltages (5.1k Rd on the daughterboard) to learn the port's current (default / 1.5 A / 3 A).
USB_CABLE = 'hub'

# RP2350B QFN-80 pins (GPIOn -> pad). Power, QSPI, USB, crystal, SWD and RUN are fixed by the chip.
GPIO_PAD = {0: 77, 1: 78, 2: 79, 3: 80, 4: 1, 5: 2, 6: 3, 7: 4, 8: 6, 9: 7, 10: 8, 11: 9, 12: 11, 13: 12, 14: 13,
            15: 14, 16: 16, 17: 17, 18: 18, 19: 19, 20: 20, 21: 21, 22: 22, 23: 23, 24: 25, 25: 26, 26: 27, 27: 28,
            28: 36, 29: 37, 30: 38, 31: 39, 32: 40, 33: 42, 34: 43, 35: 44, 36: 45, 37: 46, 38: 47, 39: 48,
            40: 49, 41: 52, 42: 53, 43: 54, 44: 55, 45: 56, 46: 57, 47: 58}

# Pin map. On the board the chip sits under the spacebar, turned so pads 1-20 (GPIO4-20) face the keys
# above and pads 21-40 face right (towards the encoder and screen connectors at the board's right edge); the
# front-facing pads (GPIO40-47) take the LED data and enable.
PINMAP = {}
_matrix = list(range(4, 24))
_order = ['COL%d' % c for c in range(7)] + ['ROW%d' % r for r in range(6)] + ['COL%d' % c for c in range(7, 14)]
assert len(_order) == len(_matrix)
for g, n in zip(_matrix, _order):
    PINMAP[g] = n
# Encoder and screen on the right side, plus the front side's pads. The LCD (ST7789T3) uses SPI1 (SCK GPIO26,
# TX GPIO27); CS is a plain GPIO (software chip select); its backlight is PWM on GPIO42. The touch controller
# (CST328) is on I2C1 (SDA GPIO46, SCL GPIO47); the module has its own I2C pull-ups (4.7k, behind its level
# shifter). Its reset shares LCD_RST at J4, and its interrupt line isn't wired: the channel between the key rows
# to J4 has no room for a twelfth line, so the firmware polls the touch controller. GPIO29 and GPIO31 stay free:
# their pads sit between the crystal's and SWD's lines with no way out on two layers; GPIO33-39 (the chip's
# bottom pads) are boxed in by the rows' fan-out.
PINMAP.update({24: 'ENC_A', 25: 'ENC_B', 26: 'LCD_SCK', 27: 'LCD_MOSI', 28: 'LCD_CS', 30: 'LCD_DC',
               32: 'LCD_RST', 42: 'LCD_BL', 46: 'TP_SDA', 47: 'TP_SCL',
               43: 'COL14', 40: 'LED_DATA_3V3', 41: 'LED_EN'})
if USB_CABLE == 'cc':
    PINMAP[42] = 'CC1'      # ADC2
    PINMAP[43] = 'CC2'      # ADC3

POWER = {'GND', '+3V3', '+1V1', 'VBUS', 'LED_5V'}

C100N = dict(value='100nF', fp='Capacitor_SMD:C_0402_1005Metric', LCSC='C1525', MPN='Samsung CL05B104KO5NNNC')
R = lambda v, lcsc, mpn: dict(value=v, fp='Resistor_SMD:R_0402_1005Metric', LCSC=lcsc, MPN=mpn)

def part(ref, lib, pins, value=None, fp=None, **f):
    d = dict(ref=ref, lib=lib, pins=pins, value=value, fp=fp)
    d.update(f)
    return d

def mcu_parts():
    u1 = {'10': '+1V1', '32': '+1V1', '51': '+1V1', '65': '+1V1', '62': 'GND', '81': 'GND'}
    for p in ('5', '15', '24', '29', '41', '50', '59', '60', '64', '68', '69', '76'):
        u1[p] = '+3V3'
    u1.update({'71': 'QSPI_SCLK', '72': 'QSPI_SD0', '74': 'QSPI_SD1', '73': 'QSPI_SD2', '70': 'QSPI_SD3',
               '75': 'QSPI_SS', '35': 'RUN', '33': 'SWCLK', '34': 'SWDIO', '66': 'USB_DM_MCU', '67': 'USB_DP_MCU',
               '61': 'VREG_AVDD', '63': 'VREG_LX', '30': 'XIN', '31': 'XOUT_R'})
    for g, pad in GPIO_PAD.items():
        u1[str(pad)] = PINMAP.get(g)          # None = no connect
    P = [
        part('U1', 'MCU_RaspberryPi:RP2350B', u1, 'RP2350B', 'Package_DFN_QFN:QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm',
             LCSC='C42415655', MPN='Raspberry Pi RP2350B'),
        part('U2', 'Memory_Flash:W25Q128JVS', {'8': '+3V3', '6': 'QSPI_SCLK', '5': 'QSPI_SD0', '2': 'QSPI_SD1',
             '3': 'QSPI_SD2', '7': 'QSPI_SD3', '1': 'QSPI_SS', '4': 'GND'}, 'W25Q128JVSIQ',
             'Package_SO:SOIC-8_5.3x5.3mm_P1.27mm', LCSC='C97521', MPN='Winbond W25Q128JVSIQ'),
        part('U3', 'Regulator_Linear:ME6211C33M5', {'5': '+3V3', '2': 'GND', '1': 'VBUS', '3': 'VBUS', '4': None},
             'ME6211C33M5G-N', 'Package_TO_SOT_SMD:SOT-23-5', LCSC='C82942', MPN='Microne ME6211C33M5G-N'),
        part('U4', '74xGxx:74AHCT1G125', {'2': 'LED_DATA_3V3', '4': 'LED_DATA_5V', '1': 'GND', '3': 'GND',
             '5': 'LED_5V'}, '74AHCT1G125', 'Package_TO_SOT_SMD:SOT-23-5', LCSC='C7484', MPN='TI SN74AHCT1G125DBVR'),
        part('Y1', 'Device:Crystal_GND24', {'1': 'XIN', '3': 'XOUT', '2': 'GND', '4': 'GND'}, 'ABM8-272-T3',
             'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', LCSC='C20625731', MPN='Abracon ABM8-272-T3'),
        part('L1', 'Device:L', {'1': '+1V1', '2': 'VREG_LX'}, '3.3uH', 'Dachshund70:L_Abracon_AOTA-B201610S3R3-101-T',
             LCSC='C42411119', MPN='Abracon AOTA-B201610S3R3-101-T'),
        part('Q1', 'Transistor_FET:AO3401A', {'1': 'Q1_G', '2': 'VBUS', '3': 'LED_5V'}, 'AO3401A',
             'Package_TO_SOT_SMD:SOT-23', LCSC='C15127', MPN='AO3401A'),
        part('Q2', 'Transistor_FET:2N7002', {'1': 'LED_EN', '2': 'GND', '3': 'Q2_D'}, '2N7002',
             'Package_TO_SOT_SMD:SOT-23', LCSC='C8545', MPN='2N7002'),
        part('R1', 'Device:R_Small', {'1': 'USB_DP_MCU', '2': 'USB_DP'}, **R('27', 'C25100', 'UNI-ROYAL 0402WGF270JTCE')),
        part('R2', 'Device:R_Small', {'1': 'USB_DM_MCU', '2': 'USB_DM'}, **R('27', 'C25100', 'UNI-ROYAL 0402WGF270JTCE')),
        part('R3', 'Device:R_Small', {'1': 'XOUT_R', '2': 'XOUT'}, **R('1k', 'C11702', 'UNI-ROYAL 0402WGF1001TCE')),
        part('R4', 'Device:R_Small', {'1': 'QSPI_SS', '2': 'BOOT_SW'}, **R('1k', 'C11702', 'UNI-ROYAL 0402WGF1001TCE')),
        part('R5', 'Device:R_Small', {'1': '+3V3', '2': 'RUN'}, **R('10k', 'C25744', 'UNI-ROYAL 0402WGF1002TCE')),
        part('R6', 'Device:R_Small', {'1': 'VBUS', '2': 'Q1_G'}, **R('100k', 'C25741', 'UNI-ROYAL 0402WGF1003TCE')),
        part('R7', 'Device:R_Small', {'1': 'Q1_G', '2': 'Q2_D'}, **R('10k', 'C25744', 'UNI-ROYAL 0402WGF1002TCE')),
        part('R8', 'Device:R_Small', {'1': 'LED_EN', '2': 'GND'}, **R('100k', 'C25741', 'UNI-ROYAL 0402WGF1003TCE')),
        part('R9', 'Device:R_Small', {'1': 'LED_DATA_5V', '2': 'LED_DIN'}, **R('33', 'C25105', 'UNI-ROYAL 0402WGF330JTCE')),
        part('R10', 'Device:R_Small', {'1': '+3V3', '2': 'QSPI_SS'}, **R('10k', 'C25744', 'UNI-ROYAL 0402WGF1002TCE')),
        part('R11', 'Device:R_Small', {'1': '+3V3', '2': 'VREG_AVDD'}, **R('33', 'C25105', 'UNI-ROYAL 0402WGF330JTCE')),
        part('SW1', 'Switch:SW_Push', {'1': 'BOOT_SW', '2': 'GND'}, 'BOOT', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A',
             LCSC='C318884', MPN='XKB TS-1187A-B-A-B'),
        part('SW2', 'Switch:SW_Push', {'1': 'RUN', '2': 'GND'}, 'RESET', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A',
             LCSC='C318884', MPN='XKB TS-1187A-B-A-B'),
    ]
    tp = [('TP1', 'VBUS', 1.5), ('TP2', '+3V3', 1.5), ('TP3', 'GND', 1.5), ('TP4', 'LED_5V', 1.5),
          ('TP5', 'SWDIO', 1.0), ('TP6', 'SWCLK', 1.0)]
    for ref, net, d in tp:
        P.append(part(ref, 'Connector:TestPoint', {'1': net}, net, 'TestPoint:TestPoint_Pad_D%.1fmm' % d, bom=False))
    caps = [('C1', '+3V3'), ('C2', '+3V3'), ('C3', '+3V3'), ('C4', '+3V3'), ('C5', '+3V3'), ('C6', '+3V3'),
            ('C7', '+1V1'), ('C8', '+1V1'), ('C11', '+3V3'), ('C12', '+3V3'), ('C15', '+3V3'), ('C22', 'LED_5V'),
            ('C24', '+3V3'), ('C25', '+3V3'), ('C26', '+3V3')]
    for ref, net in caps:
        P.append(part(ref, 'Device:C_Small', {'1': net, '2': 'GND'}, **C100N))
    C47 = dict(value='4.7uF', fp='Capacitor_SMD:C_0402_1005Metric', LCSC='C23733', MPN='Samsung CL05A475MP5NRNC')
    CREG = dict(C47, fp='Dachshund70:C_0402_1005Metric_RP2350_VREG')
    P += [part('C9', 'Device:C_Small', {'1': '+3V3', '2': 'GND'}, **CREG),
          part('C10', 'Device:C_Small', {'1': '+1V1', '2': 'GND'}, **CREG),
          part('C27', 'Device:C_Small', {'1': 'VREG_AVDD', '2': 'GND'}, **C47),
          part('C13', 'Device:C_Small', {'1': 'XIN', '2': 'GND'}, '15pF', 'Capacitor_SMD:C_0402_1005Metric',
               LCSC='C1548', MPN='FH 0402CG150J500NT'),
          part('C14', 'Device:C_Small', {'1': 'XOUT', '2': 'GND'}, '15pF', 'Capacitor_SMD:C_0402_1005Metric',
               LCSC='C1548', MPN='FH 0402CG150J500NT'),
          part('C16', 'Device:C_Small', {'1': 'VBUS', '2': 'GND'}, '10uF', 'Capacitor_SMD:C_0603_1608Metric',
               LCSC='C19702', MPN='Samsung CL10A106KP8NNNC'),
          part('C17', 'Device:C_Small', {'1': '+3V3', '2': 'GND'}, '10uF', 'Capacitor_SMD:C_0402_1005Metric',
               LCSC='C15525', MPN='Samsung CL05A106MQ5NUNC'),
          part('C19', 'Device:C_Small', {'1': 'VBUS', '2': 'Q1_G'}, **C100N),
          part('C23', 'Device:C_Small', {'1': '+3V3', '2': 'GND'}, '10uF', 'Capacitor_SMD:C_0603_1608Metric',
               LCSC='C19702', MPN='Samsung CL10A106KP8NNNC')]
    # LED_5V bulk: the switch's own 22 uF plus two more at the far ends of the chain's power plane.
    C22U = dict(value='22uF', fp='Capacitor_SMD:C_0805_2012Metric', LCSC='C45783', MPN='Samsung CL21A226MAQNNNE')
    for ref in ('C18', 'C20', 'C21'):
        P.append(part(ref, 'Device:C_Small', {'1': 'LED_5V', '2': 'GND'}, **C22U))
    if USB_CABLE == 'hub':
        P.append(part('J1', 'Connector_Generic_MountingPin:Conn_01x06_MountingPin',
                      {'1': 'VBUS', '2': 'USB_DM', '3': 'USB_DP', '4': 'GND', '5': None, '6': None, 'MP': 'GND'},
                      'USB in (JST-SH 6P, hub)', 'Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal',
                      LCSC='C160405', MPN='JST SM06B-SRSS-TB(LF)(SN)'))
    elif USB_CABLE == 'udb':
        P.append(part('J1', 'Connector_Generic_MountingPin:Conn_01x04_MountingPin',
                      {'1': 'VBUS', '2': 'USB_DM', '3': 'USB_DP', '4': 'GND', 'MP': 'GND'}, 'USB in (JST-SH 4P, UDB)',
                      'Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal', LCSC='C160404',
                      MPN='JST SM04B-SRSS-TB(LF)(SN)'))
    else:
        P.append(part('J1', 'Connector_Generic_MountingPin:Conn_01x08_MountingPin',
                      {'1': 'VBUS', '2': 'VBUS', '3': 'USB_DM', '4': 'USB_DP', '5': 'CC1', '6': 'CC2', '7': 'GND',
                       '8': 'GND', 'MP': 'GND'}, 'USB in (JST-SH 8P)',
                      'Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal', LCSC='C160407',
                      MPN='JST SM08B-SRSS-TB(LF)(SN)'))
        # CC sense: 1k series + 100 nF at the ADC pins (the 5.1k Rd sits on the daughterboard).
        P += [part('R12', 'Device:R_Small', {'1': 'CC1', '2': 'CC1_ADC'}, **R('1k', 'C11702', 'UNI-ROYAL 0402WGF1001TCE')),
              part('R13', 'Device:R_Small', {'1': 'CC2', '2': 'CC2_ADC'}, **R('1k', 'C11702', 'UNI-ROYAL 0402WGF1001TCE')),
              part('C28', 'Device:C_Small', {'1': 'CC1_ADC', '2': 'GND'}, **C100N),
              part('C29', 'Device:C_Small', {'1': 'CC2_ADC', '2': 'GND'}, **C100N)]
        u1 = P[0]['pins']
        for k, v in list(u1.items()):
            if v in ('CC1', 'CC2'): u1[k] = v + '_ADC'
    # Encoder board (hardware/Dachshund70-Encoder): A/B to GPIOs, its push switch in the matrix at row 0,
    # column 14 through D114 here (COL14 out to the switch, ENC_SW back to D114's anode).
    P.append(part('J5', 'Connector_Generic_MountingPin:Conn_01x05_MountingPin',
                  {'1': 'COL14', '2': 'ENC_A', '3': 'GND', '4': 'ENC_B', '5': 'ENC_SW', 'MP': 'GND'}, 'Encoder (JST-SH 5P)',
                  'Connector_JST:JST_SH_SM05B-SRSS-TB_1x05-1MP_P1.00mm_Horizontal', LCSC='C136657',
                  MPN='JST SM05B-SRSS-TB(LF)(SN)'))
    C10N = dict(value='10nF', fp='Capacitor_SMD:C_0402_1005Metric', LCSC='C15195', MPN='Samsung CL05B103KB5NNNC')
    P += [part('C30', 'Device:C_Small', {'1': 'ENC_A', '2': 'GND'}, **C10N),
          part('C31', 'Device:C_Small', {'1': 'ENC_B', '2': 'GND'}, **C10N)]
    P.append(part('D114', 'Device:D', {'1': 'ROW0', '2': 'ENC_SW'}, '1N4148W', 'Diode_SMD:D_SOD-123',
                  LCSC='C81598', MPN='1N4148W'))
    # Waveshare 2.8" Capacitive Touch LCD (240 x 320, ST7789T3 + CST328), in its 13-pin GH1.25 connector's order
    # (a pin 1 to pin 1 GH1.25 cable). MISO isn't used by the module; TP_RST shares LCD_RST; TP_INT isn't wired.
    P.append(part('J4', 'Connector_Generic_MountingPin:Conn_01x13_MountingPin',
                  {'1': '+3V3', '2': 'GND', '3': None, '4': 'LCD_MOSI', '5': 'LCD_SCK', '6': 'LCD_CS', '7': 'LCD_DC',
                   '8': 'LCD_RST', '9': 'LCD_BL', '10': 'TP_SDA', '11': 'TP_SCL', '12': None, '13': 'LCD_RST',
                   'MP': 'GND'}, 'Display (Waveshare 2.8 in touch LCD, 13P GH1.25)',
                  'Connector_JST:JST_GH_SM13B-GHS-TB_1x13-1MP_P1.25mm_Horizontal', LCSC='C54618752',
                  MPN='Lingqiang LQ-GH1.25-13PWT (JST GH compatible, SM13B-GHS-TB footprint)'))
    return P

def key_parts():
    P = []
    ks = keys()
    for k in ks:
        n = k['ref'][2:]
        P.append(part(k['ref'], 'Switch:SW_Push', {'1': 'KD' + n, '2': 'COL%d' % k['col']},
                      'MX %s (%gu%s)' % (k['label'], max(k['w'], k['h']), ' vertical' if k['h'] > 1 else ''),
                      'Keyswitch:' + k['sw_fp'], LCSC='C49352235',
                      MPN='HanElectricity CPG151101S11-2 (Kailh-pattern hot-swap socket; switch not included)'))
        P.append(part('D' + n, 'Device:D', {'1': 'ROW%d' % k['row'], '2': 'KD' + n}, '1N4148W', 'Diode_SMD:D_SOD-123',
                      LCSC='C81598', MPN='1N4148W'))
    nled = len(ks)
    for k in sorted(ks, key=lambda k: k['led']):
        i = k['led']
        din = 'LED_DIN' if i == 1 else 'LED_D%d' % (i - 1)
        dout = None if i == nled else 'LED_D%d' % i
        P.append(part('LED%d' % i, 'LED:SK6812MINI-E', {'1': 'GND', '2': din, '3': 'LED_5V', '4': dout},
                      'SK6812MINI-E (%s)' % k['label'],
                      'Dachshund70:LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount_Cutout3.4', LCSC='C5378731',
                      MPN='OPSCO SK6812MINI-EA'))
        P.append(part('C%d' % (100 + i), 'Device:C_Small', {'1': 'LED_5V', '2': 'GND'}, **C100N))
    st = 0
    for k in ks:
        if k['stab']:
            st += 1
            k['st_ref'] = 'ST%d' % st
            P.append(part('ST%d' % st, 'Mechanical:MountingHole', {}, 'Stab %s %gu%s' % (k['label'], max(k['w'], k['h']),
                          ' vertical' if k['h'] > 1 else ''), 'Keyswitch:' + k['stab'][0], bom=False))
    return P

def parts():
    return mcu_parts() + key_parts()

if __name__ == '__main__':
    ps = parts()
    print(len(ps))
    nets = {}
    for p in ps:
        for pin, n in p['pins'].items():
            if n: nets.setdefault(n, []).append(p['ref'] + '.' + pin)
    for n, v in sorted(nets.items()):
        if len(v) < 2: print('single', n, v)
    print(len(nets), 'nets')
