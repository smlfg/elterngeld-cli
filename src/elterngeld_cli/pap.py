import math


def _ceil(x):
    return math.ceil(x)

def _floor(x):
    return math.floor(x)

def _floor_cent(x):
    return math.floor(x * 100) / 100


class _Eingang:
    pass

class _Ausgang:
    pass

class _PAPBasis:
    def __init__(self, ein):
        self._ein = ein
        self._aus = _Ausgang()
        self._aus.BK = 0
        self._aus.LSTLZZ = 0
        self._aus.SOLZLZZ = 0

    def ausfuehren(self):
        self.start()
        return self._aus

class PAP_2024(_PAPBasis):
    JAHR = 2024
    def __init__(self, ein):
        super().__init__(ein)
        self.ALTE = 0
        self.ANP = 0
        self.ANTEIL1 = 0
        self.BBGKVPV = 0
        self.BBGRV = 0
        self.DIFF = 0
        self.EFA = 0
        self.FVB = 0
        self.FVBZ = 0
        self.GFB = 0
        self.HOCH = 0
        self.JBMG = 0
        self.JLFREIB = 0
        self.JLHINZU = 0
        self.JW = 0
        self.KFB = 0
        self.KVSATZAG = 0
        self.KVSATZAN = 0
        self.KZTAB = 1
        self.LSTJAHR = 0
        self.PVSATZAG = 0
        self.PVSATZAN = 0
        self.MIST = 0
        self.RVSATZAN = 0
        self.RW = 0
        self.SAP = 0
        self.SOLZFREI = 0
        self.SOLZJ = 0
        self.SOLZMIN = 0
        self.ST = 0
        self.ST1 = 0
        self.ST2 = 0
        self.VERGL = 0
        self.VHB = 0
        self.VKV = 0
        self.VSP = 0
        self.VSPN = 0
        self.VSP1 = 0
        self.VSP2 = 0
        self.VSP3 = 0
        self.W1STKL5 = 0
        self.W2STKL5 = 0
        self.W3STKL5 = 0
        self.X = 0
        self.Y = 0
        self.ZRE4 = 0
        self.ZRE4J = 0
        self.ZRE4VP = 0
        self.ZTABFB = 0
        self.ZVBEZ = 0
        self.ZVBEZJ = 0
        self.ZVE = 0
        self.ZX = 0
        self.ZZX = 0

    def start(self):
        self.LST2024();

    def LST2024(self):
        self.MPARA();
        self.MRE4JL();
        self.MRE4();
        self.MRE4ABZ();
        self.MBERECH();

    def MPARA(self):
        if (self._ein.KRV < 2):
            if (self._ein.KRV == 0):
                self.BBGRV = 90600;
            else:
                self.BBGRV = 89400;
            self.RVSATZAN = 0.093;
        self.BBGKVPV = 62100;
        self.KVSATZAN = self._ein.KVZ / 2 / 100 + 0.07;
        self.KVSATZAG = 0.0085 + 0.07;
        if (self._ein.PVS == 1):
            self.PVSATZAN = 0.022;
            self.PVSATZAG = 0.012;
        else:
            self.PVSATZAN = 0.017;
            self.PVSATZAG = 0.017;
        if (self._ein.PVZ == 1):
            self.PVSATZAN = self.PVSATZAN + 0.006;
        else:
            self.PVSATZAN = self.PVSATZAN - self._ein.PVA * 0.0025;
        self.W1STKL5 = 13279;
        self.W2STKL5 = 33380;
        self.W3STKL5 = 222260;
        self.GFB = 11604;
        self.SOLZFREI = 18130;

    def MRE4JL(self):
        if (self._ein.LZZ == 1):
            self.ZRE4J = self._ein.RE4 / 100;
            self.ZVBEZJ = self._ein.VBEZ / 100;
            self.JLFREIB = self._ein.LZZFREIB / 100;
            self.JLHINZU = self._ein.LZZHINZU / 100;
        elif (self._ein.LZZ == 2):
            self.ZRE4J = (self._ein.RE4 * 12) / 100;
            self.ZVBEZJ = (self._ein.VBEZ * 12) / 100;
            self.JLFREIB = (self._ein.LZZFREIB * 12) / 100;
            self.JLHINZU = (self._ein.LZZHINZU * 12) / 100;
        elif (self._ein.LZZ == 3):
            self.ZRE4J = (self._ein.RE4 * 360) / 7 / 100;
            self.ZVBEZJ = (self._ein.VBEZ * 360) / 7 / 100;
            self.JLFREIB = (self._ein.LZZFREIB * 360) / 7 / 100;
            self.JLHINZU = (self._ein.LZZHINZU * 360) / 7 / 100;
        else:
            self.ZRE4J = (self._ein.RE4 * 360) / 100;
            self.ZVBEZJ = (self._ein.VBEZ * 360) / 100;
            self.JLFREIB = (self._ein.LZZFREIB * 360) / 100;
            self.JLHINZU = (self._ein.LZZHINZU * 360) / 100;
        if (self._ein.AF == 0):
            self._ein.F = 1;

    def MRE4(self):
        self.FVBZ = 0;
        self.FVB = 0;
        self.MRE4ALTE();

    def MRE4ALTE(self):
        self.ALTE = 0;

    def MRE4ABZ(self):
        self.ZRE4 = self.ZRE4J - self.FVB - self.ALTE - self.JLFREIB + self.JLHINZU;
        if (self.ZRE4 < 0):
            self.ZRE4 = 0;
        self.ZRE4VP = self.ZRE4J;
        self.ZVBEZ = self.ZVBEZJ - self.FVB;
        if (self.ZVBEZ < 0):
            self.ZVBEZ = 0;

    def MBERECH(self):
        self.MZTABFB();
        self.MLSTJAHR();
        self.LSTJAHR = self.ST * self._ein.F;
        self.UPLSTLZZ();
        self.UPVKVLZZ();
        if (self._ein.ZKF > 0):
            self.ZTABFB = self.ZTABFB + self.KFB;
            self.MRE4ABZ();
            self.MLSTJAHR();
            self.JBMG = self.ST * self._ein.F;
        else:
            self.JBMG = self.LSTJAHR;
        self.MSOLZ();

    def MZTABFB(self):
        self.ANP = 0;
        if (self.ZVBEZ >= 0):
            if (self.ZVBEZ < self.FVBZ):
                self.FVBZ = self.ZVBEZ;
        if (self._ein.STKL < 6):
            if (self.ZVBEZ > 0):
                if (self.ZVBEZ - self.FVBZ < 102):
                    self.ANP = _ceil(self.ZVBEZ - self.FVBZ);
                else:
                    self.ANP = 102;
        else:
            self.FVBZ = 0;
        if (self._ein.STKL < 6):
            if (self.ZRE4 > self.ZVBEZ):
                if (self.ZRE4 - self.ZVBEZ < 1230):
                    self.ANP = _ceil(self.ANP + self.ZRE4 - self.ZVBEZ);
                else:
                    self.ANP = self.ANP + 1230;
        self.KZTAB = 1;
        if (self._ein.STKL == 1):
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 9312;
        elif (self._ein.STKL == 2):
            self.EFA = 4260;
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 9312;
        elif (self._ein.STKL == 3):
            self.KZTAB = 2;
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 9312;
        elif (self._ein.STKL == 4):
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 4656;
        elif (self._ein.STKL == 5):
            self.SAP = 36;
            self.KFB = 0;
        else:
            self.KFB = 0;
        self.ZTABFB = self.EFA + self.ANP + self.SAP + self.FVBZ;

    def MLSTJAHR(self):
        self.UPEVP();
        self.ZVE = self.ZRE4 - self.ZTABFB - self.VSP;
        self.UPMLST();

    def UPVKVLZZ(self):
        self.UPVKV();
        self.JW = self.VKV;
        self.UPANTEIL();
        self._aus.VKVLZZ = self.ANTEIL1;

    def UPVKV(self):
        if (self._ein.PKV > 0):
            if (self.VSP2 > self.VSP3):
                self.VKV = self.VSP2 * 100;
            else:
                self.VKV = self.VSP3 * 100;
        else:
            self.VKV = 0;

    def UPLSTLZZ(self):
        self.JW = self.LSTJAHR * 100;
        self.UPANTEIL();
        self._aus.LSTLZZ = self.ANTEIL1;

    def UPMLST(self):
        if (self.ZVE < 1):
            self.ZVE = 0;
            self.X = 0;
        else:
            self.X = _floor(self.ZVE / self.KZTAB);
        if (self._ein.STKL < 5):
            self.UPTAB24();
        else:
            self.MST5_6();

    def UPEVP(self):
        if (self._ein.KRV > 1):
            self.VSP1 = 0;
        else:
            if (self.ZRE4VP > self.BBGRV):
                self.ZRE4VP = self.BBGRV;
            self.VSP1 = self.ZRE4VP * self.RVSATZAN;
        self.VSP2 = 0.12 * self.ZRE4VP;
        if (self._ein.STKL == 3):
            self.VHB = 3000;
        else:
            self.VHB = 1900;
        if (self.VSP2 > self.VHB):
            self.VSP2 = self.VHB;
        self.VSPN = _ceil(self.VSP1 + self.VSP2);
        self.MVSP();
        if (self.VSPN > self.VSP):
            self.VSP = self.VSPN;

    def MVSP(self):
        if (self.ZRE4VP > self.BBGKVPV):
            self.ZRE4VP = self.BBGKVPV;
        if (self._ein.PKV > 0):
            if (self._ein.STKL == 6):
                self.VSP3 = 0;
            else:
                self.VSP3 = (self._ein.PKPV * 12) / 100;
                if (self._ein.PKV == 2):
                    self.VSP3 = self.VSP3 - self.ZRE4VP * (self.KVSATZAG + self.PVSATZAG);
        else:
            self.VSP3 = self.ZRE4VP * (self.KVSATZAN + self.PVSATZAN);
        self.VSP = _ceil(self.VSP3 + self.VSP1);

    def MST5_6(self):
        self.ZZX = self.X;
        if (self.ZZX > self.W2STKL5):
            self.ZX = self.W2STKL5;
            self.UP5_6();
            if (self.ZZX > self.W3STKL5):
                self.ST = _floor(
                self.ST + (self.W3STKL5 - self.W2STKL5) * 0.42,
                );
                self.ST = _floor(
                self.ST + (self.ZZX - self.W3STKL5) * 0.45,
                );
            else:
                self.ST = _floor(
                self.ST + (self.ZZX - self.W2STKL5) * 0.42,
                );
        else:
            self.ZX = self.ZZX;
            self.UP5_6();
            if (self.ZZX > self.W1STKL5):
                self.VERGL = self.ST;
                self.ZX = self.W1STKL5;
                self.UP5_6();
                self.HOCH = _floor(
                self.ST + (self.ZZX - self.W1STKL5) * 0.42,
                );
                if (self.HOCH < self.VERGL):
                    self.ST = self.HOCH;
                else:
                    self.ST = self.VERGL;

    def UP5_6(self):
        self.X = self.ZX * 1.25;
        self.UPTAB24();
        self.ST1 = self.ST;
        self.X = self.ZX * 0.75;
        self.UPTAB24();
        self.ST2 = self.ST;
        self.DIFF = (self.ST1 - self.ST2) * 2;
        self.MIST = _floor(self.ZX * 0.14);
        if (self.MIST > self.DIFF):
            self.ST = self.MIST;
        else:
            self.ST = self.DIFF;

    def MSOLZ(self):
        self.SOLZFREI = self.SOLZFREI * self.KZTAB;
        if (self.JBMG > self.SOLZFREI):
            self.SOLZJ = _floor_cent((self.JBMG * 5.5) / 100);
            self.SOLZMIN = ((self.JBMG - self.SOLZFREI) * 11.9) / 100;
            if (self.SOLZMIN < self.SOLZJ):
                self.SOLZJ = self.SOLZMIN;
            self.JW = self.SOLZJ * 100;
            self.UPANTEIL();
            self._aus.SOLZLZZ = self.ANTEIL1;
        else:
            self._aus.SOLZLZZ = 0;
        if (self._ein.R > 0):
            self.JW = self.JBMG * 100;
            self.UPANTEIL();
            self._aus.BK = self.ANTEIL1;
        else:
            self._aus.BK = 0;

    def UPANTEIL(self):
        if (self._ein.LZZ == 1):
            self.ANTEIL1 = self.JW;
        elif (self._ein.LZZ == 2):
            self.ANTEIL1 = _floor(self.JW / 12);
        elif (self._ein.LZZ == 3):
            self.ANTEIL1 = _floor((self.JW * 7) / 360);
        else:
            self.ANTEIL1 = _floor(self.JW / 360);

    def UPTAB24(self):
        if (self.X < self.GFB + 1):
            self.ST = 0;
        elif (self.X < 17006):
            self.Y = (self.X - self.GFB) / 10000;
            self.RW = self.Y * 922.98;
            self.RW = self.RW + 1400;
            self.ST = _floor(self.RW * self.Y);
        elif (self.X < 66761):
            self.Y = (self.X - 17005) / 10000;
            self.RW = self.Y * 181.19;
            self.RW = self.RW + 2397;
            self.RW = self.RW * self.Y;
            self.ST = _floor(self.RW + 1025.38);
        elif (self.X < 277826):
            self.ST = _floor(self.X * 0.42 - 10602.13);
        else:
            self.ST = _floor(self.X * 0.45 - 18936.88);
        self.ST = self.ST * self.KZTAB;

class PAP_2025(_PAPBasis):
    JAHR = 2025
    def __init__(self, ein):
        super().__init__(ein)
        self.ALTE = 0
        self.ANP = 0
        self.ANTEIL1 = 0
        self.BBGKVPV = 0
        self.BBGRV = 0
        self.DIFF = 0
        self.EFA = 0
        self.FVB = 0
        self.FVBZ = 0
        self.GFB = 0
        self.HOCH = 0
        self.JBMG = 0
        self.JLFREIB = 0
        self.JLHINZU = 0
        self.JW = 0
        self.KFB = 0
        self.KVSATZAG = 0
        self.KVSATZAN = 0
        self.KZTAB = 1
        self.LSTJAHR = 0
        self.MIST = 0
        self.PVSATZAG = 0
        self.PVSATZAN = 0
        self.RVSATZAN = 0
        self.RW = 0
        self.SAP = 0
        self.SOLZFREI = 0
        self.SOLZJ = 0
        self.SOLZMIN = 0
        self.ST = 0
        self.ST1 = 0
        self.ST2 = 0
        self.VERGL = 0
        self.VHB = 0
        self.VKV = 0
        self.VSP = 0
        self.VSPN = 0
        self.VSP1 = 0
        self.VSP2 = 0
        self.VSP3 = 0
        self.W1STKL5 = 0
        self.W2STKL5 = 0
        self.W3STKL5 = 0
        self.X = 0
        self.Y = 0
        self.ZRE4 = 0
        self.ZRE4J = 0
        self.ZRE4VP = 0
        self.ZTABFB = 0
        self.ZVBEZ = 0
        self.ZVBEZJ = 0
        self.ZVE = 0
        self.ZX = 0
        self.ZZX = 0

    def start(self):
        self.LST2025();

    def LST2025(self):
        self.MPARA();
        self.MRE4JL();
        self.MRE4();
        self.MRE4ABZ();
        self.MBERECH();

    def MPARA(self):
        if (self._ein.KRV <= 1):
            self.BBGRV = 96600;
            self.RVSATZAN = 0.093;
        self.BBGKVPV = 66150;
        self.KVSATZAN = self._ein.KVZ / 2 / 100 + 0.07;
        self.KVSATZAG = 0.0125 + 0.07;
        if (self._ein.PVS == 1):
            self.PVSATZAN = 0.023;
            self.PVSATZAG = 0.013;
        else:
            self.PVSATZAN = 0.018;
            self.PVSATZAG = 0.018;
        if (self._ein.PVZ == 1):
            self.PVSATZAN = self.PVSATZAN + 0.006;
        else:
            self.PVSATZAN = self.PVSATZAN - self._ein.PVA * 0.0025;
        self.W1STKL5 = 13785;
        self.W2STKL5 = 34240;
        self.W3STKL5 = 222260;
        self.GFB = 12096;
        self.SOLZFREI = 19950;

    def MRE4JL(self):
        if (self._ein.LZZ == 1):
            self.ZRE4J = self._ein.RE4 / 100;
            self.ZVBEZJ = self._ein.VBEZ / 100;
            self.JLFREIB = self._ein.LZZFREIB / 100;
            self.JLHINZU = self._ein.LZZHINZU / 100;
        elif (self._ein.LZZ == 2):
            self.ZRE4J = (self._ein.RE4 * 12) / 100;
            self.ZVBEZJ = (self._ein.VBEZ * 12) / 100;
            self.JLFREIB = (self._ein.LZZFREIB * 12) / 100;
            self.JLHINZU = (self._ein.LZZHINZU * 12) / 100;
        elif (self._ein.LZZ == 3):
            self.ZRE4J = (self._ein.RE4 * 360) / 7 / 100;
            self.ZVBEZJ = (self._ein.VBEZ * 360) / 7 / 100;
            self.JLFREIB = (self._ein.LZZFREIB * 360) / 7 / 100;
            self.JLHINZU = (self._ein.LZZHINZU * 360) / 7 / 100;
        else:
            self.ZRE4J = (self._ein.RE4 * 360) / 100;
            self.ZVBEZJ = (self._ein.VBEZ * 360) / 100;
            self.JLFREIB = (self._ein.LZZFREIB * 360) / 100;
            self.JLHINZU = (self._ein.LZZHINZU * 360) / 100;
        if (self._ein.AF == 0):
            self._ein.F = 1;

    def MRE4(self):
        self.FVBZ = 0;
        self.FVB = 0;
        self.MRE4ALTE();

    def MRE4ALTE(self):
        self.ALTE = 0;

    def MRE4ABZ(self):
        self.ZRE4 = self.ZRE4J - self.FVB - self.ALTE - self.JLFREIB + self.JLHINZU;
        if (self.ZRE4 < 0):
            self.ZRE4 = 0;
        self.ZRE4VP = self.ZRE4J;
        self.ZVBEZ = self.ZVBEZJ - self.FVB;
        if (self.ZVBEZ < 0):
            self.ZVBEZ = 0;

    def MBERECH(self):
        self.MZTABFB();
        self.MLSTJAHR();
        self.LSTJAHR = self.ST * self._ein.F;
        self.UPLSTLZZ();
        self.UPVKVLZZ();
        if (self._ein.ZKF > 0):
            self.ZTABFB = self.ZTABFB + self.KFB;
            self.MRE4ABZ();
            self.MLSTJAHR();
            self.JBMG = self.ST * self._ein.F;
        else:
            self.JBMG = self.LSTJAHR;
        self.MSOLZ();

    def MZTABFB(self):
        self.ANP = 0;
        if (self.ZVBEZ >= 0):
            if (self.ZVBEZ < self.FVBZ):
                self.FVBZ = self.ZVBEZ;
        if (self._ein.STKL < 6):
            if (self.ZVBEZ > 0):
                if (self.ZVBEZ - self.FVBZ < 102):
                    self.ANP = _ceil(self.ZVBEZ - self.FVBZ);
                else:
                    self.ANP = 102;
        else:
            self.FVBZ = 0;
        if (self._ein.STKL < 6):
            if (self.ZRE4 > self.ZVBEZ):
                if (self.ZRE4 - self.ZVBEZ < 1230):
                    self.ANP = _ceil(self.ANP + self.ZRE4 - self.ZVBEZ);
                else:
                    self.ANP = self.ANP + 1230;
        self.KZTAB = 1;
        if (self._ein.STKL == 1):
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 9600;
        elif (self._ein.STKL == 2):
            self.EFA = 4260;
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 9600;
        elif (self._ein.STKL == 3):
            self.KZTAB = 2;
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 9600;
        elif (self._ein.STKL == 4):
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 4800;
        elif (self._ein.STKL == 5):
            self.SAP = 36;
            self.KFB = 0;
        else:
            self.KFB = 0;
        self.ZTABFB = self.EFA + self.ANP + self.SAP + self.FVBZ;

    def MLSTJAHR(self):
        self.UPEVP();
        self.ZVE = self.ZRE4 - self.ZTABFB - self.VSP;
        self.UPMLST();

    def UPVKVLZZ(self):
        self.UPVKV();
        self.JW = self.VKV;
        self.UPANTEIL();
        self._aus.VKVLZZ = self.ANTEIL1;

    def UPVKV(self):
        if (self._ein.PKV > 0):
            if (self.VSP2 > self.VSP3):
                self.VKV = self.VSP2 * 100;
            else:
                self.VKV = self.VSP3 * 100;
        else:
            self.VKV = 0;

    def UPLSTLZZ(self):
        self.JW = self.LSTJAHR * 100;
        self.UPANTEIL();
        self._aus.LSTLZZ = self.ANTEIL1;

    def UPMLST(self):
        if (self.ZVE < 1):
            self.ZVE = 0;
            self.X = 0;
        else:
            self.X = _floor(self.ZVE / self.KZTAB);
        if (self._ein.STKL < 5):
            self.UPTAB25();
        else:
            self.MST5_6();

    def UPEVP(self):
        if (self._ein.KRV == 1):
            self.VSP1 = 0;
        else:
            if (self.ZRE4VP > self.BBGRV):
                self.ZRE4VP = self.BBGRV;
            self.VSP1 = self.ZRE4VP * self.RVSATZAN;
        self.VSP2 = 0.12 * self.ZRE4VP;
        if (self._ein.STKL == 3):
            self.VHB = 3000;
        else:
            self.VHB = 1900;
        if (self.VSP2 > self.VHB):
            self.VSP2 = self.VHB;
        self.VSPN = _ceil(self.VSP1 + self.VSP2);
        self.MVSP();
        if (self.VSPN > self.VSP):
            self.VSP = self.VSPN;

    def MVSP(self):
        if (self.ZRE4VP > self.BBGKVPV):
            self.ZRE4VP = self.BBGKVPV;
        if (self._ein.PKV > 0):
            if (self._ein.STKL == 6):
                self.VSP3 = 0;
            else:
                self.VSP3 = (self._ein.PKPV * 12) / 100;
                if (self._ein.PKV == 2):
                    self.VSP3 = self.VSP3 - self.ZRE4VP * (self.KVSATZAG + self.PVSATZAG);
        else:
            self.VSP3 = self.ZRE4VP * (self.KVSATZAN + self.PVSATZAN);
        self.VSP = _ceil(self.VSP3 + self.VSP1);

    def MST5_6(self):
        self.ZZX = self.X;
        if (self.ZZX > self.W2STKL5):
            self.ZX = self.W2STKL5;
            self.UP5_6();
            if (self.ZZX > self.W3STKL5):
                self.ST = _floor(
                self.ST + (self.W3STKL5 - self.W2STKL5) * 0.42,
                );
                self.ST = _floor(
                self.ST + (self.ZZX - self.W3STKL5) * 0.45,
                );
            else:
                self.ST = _floor(
                self.ST + (self.ZZX - self.W2STKL5) * 0.42,
                );
        else:
            self.ZX = self.ZZX;
            self.UP5_6();
            if (self.ZZX > self.W1STKL5):
                self.VERGL = self.ST;
                self.ZX = self.W1STKL5;
                self.UP5_6();
                self.HOCH = _floor(
                self.ST + (self.ZZX - self.W1STKL5) * 0.42,
                );
                if (self.HOCH < self.VERGL):
                    self.ST = self.HOCH;
                else:
                    self.ST = self.VERGL;

    def UP5_6(self):
        self.X = self.ZX * 1.25;
        self.UPTAB25();
        self.ST1 = self.ST;
        self.X = self.ZX * 0.75;
        self.UPTAB25();
        self.ST2 = self.ST;
        self.DIFF = (self.ST1 - self.ST2) * 2;
        self.MIST = _floor(self.ZX * 0.14);
        if (self.MIST > self.DIFF):
            self.ST = self.MIST;
        else:
            self.ST = self.DIFF;

    def MSOLZ(self):
        self.SOLZFREI = self.SOLZFREI * self.KZTAB;
        if (self.JBMG > self.SOLZFREI):
            self.SOLZJ = _floor_cent((self.JBMG * 5.5) / 100);
            self.SOLZMIN = ((self.JBMG - self.SOLZFREI) * 11.9) / 100;
            if (self.SOLZMIN < self.SOLZJ):
                self.SOLZJ = self.SOLZMIN;
            self.JW = self.SOLZJ * 100;
            self.UPANTEIL();
            self._aus.SOLZLZZ = self.ANTEIL1;
        else:
            self._aus.SOLZLZZ = 0;
        if (self._ein.R > 0):
            self.JW = self.JBMG * 100;
            self.UPANTEIL();
            self._aus.BK = self.ANTEIL1;
        else:
            self._aus.BK = 0;

    def UPANTEIL(self):
        if (self._ein.LZZ == 1):
            self.ANTEIL1 = self.JW;
        elif (self._ein.LZZ == 2):
            self.ANTEIL1 = _floor(self.JW / 12);
        elif (self._ein.LZZ == 3):
            self.ANTEIL1 = _floor((self.JW * 7) / 360);
        else:
            self.ANTEIL1 = _floor(self.JW / 360);

    def UPTAB25(self):
        if (self.X < self.GFB + 1):
            self.ST = 0;
        elif (self.X < 17444):
            self.Y = (self.X - self.GFB) / 10000;
            self.RW = self.Y * 932.3;
            self.RW = self.RW + 1400;
            self.ST = _floor(self.RW * self.Y);
        elif (self.X < 68481):
            self.Y = (self.X - 17443) / 10000;
            self.RW = self.Y * 176.64;
            self.RW = self.RW + 2397;
            self.RW = self.RW * self.Y;
            self.ST = _floor(self.RW + 1015.13);
        elif (self.X < 277826):
            self.ST = _floor(self.X * 0.42 - 10911.92);
        else:
            self.ST = _floor(self.X * 0.45 - 19246.67);
        self.ST = self.ST * self.KZTAB;

class PAP_2026(_PAPBasis):
    JAHR = 2026
    def __init__(self, ein):
        super().__init__(ein)
        self.ALTE = 0
        self.ANP = 0
        self.ANTEIL1 = 0
        self.AVSATZAN = 0
        self.BBGKVPV = 0
        self.BBGRVALV = 0
        self.DIFF = 0
        self.EFA = 0
        self.FVB = 0
        self.FVBZ = 0
        self.GFB = 0
        self.HOCH = 0
        self.JBMG = 0
        self.JLFREIB = 0
        self.JLHINZU = 0
        self.JW = 0
        self.KFB = 0
        self.KVSATZAN = 0
        self.KZTAB = 1
        self.LSTJAHR = 0
        self.MIST = 0
        self.PKPVAGZJ = 0
        self.PVSATZAN = 0
        self.RVSATZAN = 0
        self.RW = 0
        self.SAP = 0
        self.SOLZFREI = 0
        self.SOLZJ = 0
        self.SOLZMIN = 0
        self.ST = 0
        self.ST1 = 0
        self.ST2 = 0
        self.VERGL = 0
        self.VSPHB = 0
        self.VSP = 0
        self.VSPN = 0
        self.VSPALV = 0
        self.VSPKVPV = 0
        self.VSPR = 0
        self.W1STKL5 = 0
        self.W2STKL5 = 0
        self.W3STKL5 = 0
        self.X = 0
        self.Y = 0
        self.ZRE4 = 0
        self.ZRE4J = 0
        self.ZRE4VP = 0
        self.ZRE4VPR = 0
        self.ZTABFB = 0
        self.ZVBEZ = 0
        self.ZVBEZJ = 0
        self.ZVE = 0
        self.ZX = 0
        self.ZZX = 0

    def start(self):
        self.LST2026();

    def LST2026(self):
        self.MPARA();
        self.MRE4JL();
        self.MRE4();
        self.MRE4ABZ();
        self.MBERECH();

    def MPARA(self):
        self.BBGRVALV = 101400;
        self.AVSATZAN = 0.013;
        self.RVSATZAN = 0.093;
        self.BBGKVPV = 69750;
        self.KVSATZAN = self._ein.KVZ / 2 / 100 + 0.07;
        if (self._ein.PVS == 1):
            self.PVSATZAN = 0.023;
        else:
            self.PVSATZAN = 0.018;
        if (self._ein.PVZ == 1):
            self.PVSATZAN = self.PVSATZAN + 0.006;
        else:
            self.PVSATZAN = self.PVSATZAN - self._ein.PVA * 0.0025;
        self.W1STKL5 = 14071;
        self.W2STKL5 = 34939;
        self.W3STKL5 = 222260;
        self.GFB = 12348;
        self.SOLZFREI = 20350;

    def MRE4JL(self):
        if (self._ein.LZZ == 1):
            self.ZRE4J = self._ein.RE4 / 100;
            self.ZVBEZJ = self._ein.VBEZ / 100;
            self.JLFREIB = self._ein.LZZFREIB / 100;
            self.JLHINZU = self._ein.LZZHINZU / 100;
        elif (self._ein.LZZ == 2):
            self.ZRE4J = (self._ein.RE4 * 12) / 100;
            self.ZVBEZJ = (self._ein.VBEZ * 12) / 100;
            self.JLFREIB = (self._ein.LZZFREIB * 12) / 100;
            self.JLHINZU = (self._ein.LZZHINZU * 12) / 100;
        elif (self._ein.LZZ == 3):
            self.ZRE4J = (self._ein.RE4 * 360) / 7 / 100;
            self.ZVBEZJ = (self._ein.VBEZ * 360) / 7 / 100;
            self.JLFREIB = (self._ein.LZZFREIB * 360) / 7 / 100;
            self.JLHINZU = (self._ein.LZZHINZU * 360) / 7 / 100;
        else:
            self.ZRE4J = (self._ein.RE4 * 360) / 100;
            self.ZVBEZJ = (self._ein.VBEZ * 360) / 100;
            self.JLFREIB = (self._ein.LZZFREIB * 360) / 100;
            self.JLHINZU = (self._ein.LZZHINZU * 360) / 100;
        if (self._ein.AF == 0):
            self._ein.F = 1;

    def MRE4(self):
        self.FVBZ = 0;
        self.FVB = 0;
        self.MRE4ALTE();

    def MRE4ALTE(self):
        self.ALTE = 0;

    def MRE4ABZ(self):
        self.ZRE4 = self.ZRE4J - self.FVB - self.ALTE - self.JLFREIB + self.JLHINZU;
        if (self.ZRE4 < 0):
            self.ZRE4 = 0;
        self.ZRE4VP = self.ZRE4J;
        self.ZVBEZ = self.ZVBEZJ - self.FVB;
        if (self.ZVBEZ < 0):
            self.ZVBEZ = 0;

    def MBERECH(self):
        self.MZTABFB();
        self.MLSTJAHR();
        self.LSTJAHR = self.ST * self._ein.F;
        self.UPLSTLZZ();
        if (self._ein.ZKF > 0):
            self.ZTABFB = self.ZTABFB + self.KFB;
            self.MRE4ABZ();
            self.MLSTJAHR();
            self.JBMG = self.ST * self._ein.F;
        else:
            self.JBMG = self.LSTJAHR;
        self.MSOLZ();

    def MZTABFB(self):
        self.ANP = 0;
        if (self.ZVBEZ >= 0):
            if (self.ZVBEZ < self.FVBZ):
                self.FVBZ = self.ZVBEZ;
        if (self._ein.STKL < 6):
            if (self.ZVBEZ > 0):
                if (self.ZVBEZ - self.FVBZ < 102):
                    self.ANP = _ceil(self.ZVBEZ - self.FVBZ);
                else:
                    self.ANP = 102;
        else:
            self.FVBZ = 0;
        if (self._ein.STKL < 6):
            if (self.ZRE4 > self.ZVBEZ):
                if (self.ZRE4 - self.ZVBEZ < 1230):
                    self.ANP = _ceil(self.ANP + self.ZRE4 - self.ZVBEZ);
                else:
                    self.ANP = self.ANP + 1230;
        self.KZTAB = 1;
        if (self._ein.STKL == 1):
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 9756;
        elif (self._ein.STKL == 2):
            self.EFA = 4260;
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 9756;
        elif (self._ein.STKL == 3):
            self.KZTAB = 2;
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 9756;
        elif (self._ein.STKL == 4):
            self.SAP = 36;
            self.KFB = self._ein.ZKF * 4878;
        elif (self._ein.STKL == 5):
            self.SAP = 36;
            self.KFB = 0;
        else:
            self.KFB = 0;
        self.ZTABFB = self.EFA + self.ANP + self.SAP + self.FVBZ;

    def MLSTJAHR(self):
        self.UPEVP();
        self.ZVE = self.ZRE4 - self.ZTABFB - self.VSP;
        self.UPMLST();

    def UPLSTLZZ(self):
        self.JW = self.LSTJAHR * 100;
        self.UPANTEIL();
        self._aus.LSTLZZ = self.ANTEIL1;

    def UPMLST(self):
        if (self.ZVE < 1):
            self.ZVE = 0;
            self.X = 0;
        else:
            self.X = _floor(self.ZVE / self.KZTAB);
        if (self._ein.STKL < 5):
            self.UPTAB26();
        else:
            self.MST5_6();

    def UPEVP(self):
        if (self._ein.KRV == 1):
            self.VSPR = 0;
        else:
            if (self.ZRE4VP > self.BBGRVALV):
                self.ZRE4VPR = self.BBGRVALV;
            else:
                self.ZRE4VPR = self.ZRE4VP;
            self.VSPR = self.ZRE4VPR * self.RVSATZAN;
        self.MVSPKVPV();
        if (self._ein.ALV == 1):
            pass
        else:
            if (self._ein.STKL == 6):
                pass
            else:
                self.MVSPHB();

    def MVSPKVPV(self):
        if (self.ZRE4VP > self.BBGKVPV):
            self.ZRE4VPR = self.BBGKVPV;
        else:
            self.ZRE4VPR = self.ZRE4VP;
        if (self._ein.PKV > 0):
            if (self._ein.STKL == 6):
                self.VSPKVPV = 0;
            else:
                self.PKPVAGZJ = (self._ein.PKPVAGZ * 12) / 100;
                self.VSPKVPV = (self._ein.PKPV * 12) / 100;
                self.VSPKVPV = self.VSPKVPV - self.PKPVAGZJ;
                if (self.VSPKVPV < 0):
                    self.VSPKVPV = 0;
        else:
            self.VSPKVPV = _floor_cent(
            self.ZRE4VPR * (self.KVSATZAN + self.PVSATZAN),
            );
        self.VSP = _ceil(self.VSPKVPV + self.VSPR);

    def MVSPHB(self):
        if (self.ZRE4VP > self.BBGRVALV):
            self.ZRE4VPR = self.BBGRVALV;
        else:
            self.ZRE4VPR = self.ZRE4VP;
        self.VSPALV = _floor_cent(self.AVSATZAN * self.ZRE4VPR);
        self.VSPHB = _floor_cent(self.VSPALV + self.VSPKVPV);
        if (self.VSPHB > 1900):
            self.VSPHB = 1900;
        self.VSPN = _ceil(self.VSPR + self.VSPHB);
        if (self.VSPN > self.VSP):
            self.VSP = self.VSPN;

    def MST5_6(self):
        self.ZZX = self.X;
        if (self.ZZX > self.W2STKL5):
            self.ZX = self.W2STKL5;
            self.UP5_6();
            if (self.ZZX > self.W3STKL5):
                self.ST = _floor(
                self.ST + (self.W3STKL5 - self.W2STKL5) * 0.42,
                );
                self.ST = _floor(
                self.ST + (self.ZZX - self.W3STKL5) * 0.45,
                );
            else:
                self.ST = _floor(
                self.ST + (self.ZZX - self.W2STKL5) * 0.42,
                );
        else:
            self.ZX = self.ZZX;
            self.UP5_6();
            if (self.ZZX > self.W1STKL5):
                self.VERGL = self.ST;
                self.ZX = self.W1STKL5;
                self.UP5_6();
                self.HOCH = _floor(
                self.ST + (self.ZZX - self.W1STKL5) * 0.42,
                );
                if (self.HOCH < self.VERGL):
                    self.ST = self.HOCH;
                else:
                    self.ST = self.VERGL;

    def UP5_6(self):
        self.X = _floor(self.ZX * 1.25);
        self.UPTAB26();
        self.ST1 = self.ST;
        self.X = _floor(self.ZX * 0.75);
        self.UPTAB26();
        self.ST2 = self.ST;
        self.DIFF = (self.ST1 - self.ST2) * 2;
        self.MIST = _floor(self.ZX * 0.14);
        if (self.MIST > self.DIFF):
            self.ST = self.MIST;
        else:
            self.ST = self.DIFF;

    def MSOLZ(self):
        self.SOLZFREI = self.SOLZFREI * self.KZTAB;
        if (self.JBMG > self.SOLZFREI):
            self.SOLZJ = _floor_cent((self.JBMG * 5.5) / 100);
            self.SOLZMIN = ((self.JBMG - self.SOLZFREI) * 11.9) / 100;
            if (self.SOLZMIN < self.SOLZJ):
                self.SOLZJ = self.SOLZMIN;
            self.JW = self.SOLZJ * 100;
            self.UPANTEIL();
            self._aus.SOLZLZZ = self.ANTEIL1;
        else:
            self._aus.SOLZLZZ = 0;
        if (self._ein.R > 0):
            self.JW = self.JBMG * 100;
            self.UPANTEIL();
            self._aus.BK = self.ANTEIL1;
        else:
            self._aus.BK = 0;

    def UPANTEIL(self):
        if (self._ein.LZZ == 1):
            self.ANTEIL1 = self.JW;
        elif (self._ein.LZZ == 2):
            self.ANTEIL1 = _floor(self.JW / 12);
        elif (self._ein.LZZ == 3):
            self.ANTEIL1 = _floor((self.JW * 7) / 360);
        else:
            self.ANTEIL1 = _floor(self.JW / 360);

    def UPTAB26(self):
        if (self.X < self.GFB + 1):
            self.ST = 0;
        elif (self.X < 17800):
            self.Y = (self.X - self.GFB) / 10000;
            self.RW = self.Y * 914.51;
            self.RW = self.RW + 1400;
            self.ST = _floor(self.RW * self.Y);
        elif (self.X < 69879):
            self.Y = (self.X - 17799) / 10000;
            self.RW = self.Y * 173.1;
            self.RW = self.RW + 2397;
            self.RW = self.RW * self.Y;
            self.ST = _floor(self.RW + 1034.87);
        elif (self.X < 277826):
            self.ST = _floor(self.X * 0.42 - 11135.63);
        else:
            self.ST = _floor(self.X * 0.45 - 19470.38);
        self.ST = self.ST * self.KZTAB;
