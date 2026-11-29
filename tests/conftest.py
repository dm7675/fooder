import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# isolated database + known password for API tests (set before app modules are imported)
_tmp = tempfile.mkdtemp(prefix="fooder-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp, 'test.db').as_posix()}"
os.environ["APP_PASSWORD"] = "pw"
os.environ["SECRET_KEY"] = "test-secret"
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("RENDER", None)

SAMPLE_CSV = """﻿NAZIV_ROBE;SIFRA_ROBE;MARKA_ROBE;NETO_KOLICINA;JEDINICA_MJERE;MALOPRODAJNA_CIJENA_ROBE;MPC_ZA_VRIJEME_POSEBNOG_OBLIKA_PRODAJE;NAJNIZA_CIJENA_U_POSLJ_30_DANA;CIJENA_ZA_JEDINICIN_MJERE_ROBE;BARKOD_ROBE;EAN_BARKOD_ROBE;BAZNA_CIJENA_ROBE
Špageti od durum pšenične krupice;100;Combino;0,5;g (1kg);0,57;;;1,14;1;1;MPC na 2.5.2025: 0,59€
Pasirana rajčica;101;-;0,5;g (1kg);0,69;;;1,38;2;2;MPC na 2.5.2025: 0,69€
Luk crveni 1kg;102;-;1;kg (1kg);0,79;;;0,79;3;3;MPC na 2.5.2025: 0,79€
Mrkva rinfuza;103;-;1;kg (1kg);0,79;;;0,79;4;4;MPC na 2.5.2025: 0,79€
Češnjak;104;-;0,25;g (1kg);1,39;;;5,56;5;5;MPC na 2.5.2025: 1,39€
Suncokretovo ulje;105;-;0,92;ml (1 L);1,49;;;1,62;6;6;MPC na 2.5.2025: 1,49€
Mljeveno miješano meso;106;-;0,6;g (1kg);3,79;;;6,32;7;7;MPC na 2.5.2025: 3,79€
Svježa pileća prsa, bk sk, cca 500g;107;-;1;kg (1kg);;4,99;5,99;4,99;8;8;MPC na 10.9.2026: 5,99€
Jaja podni uzgoj, razred M, 10 kom.;108;-;0,58;kom (1 kom);2,99;;;0,30;9;9;MPC na 2.5.2025: 2,99€
Tvrdi ribani sir;109;-;0,1;g (1kg);1,25;;;12,50;10;10;MPC na 2.5.2025: 1,25€
Origano usitnjeni;110;-;0,012;g (1kg);0,99;;;82,50;11;11;MPC na 2.5.2025: 0,99€
Trajno mlijeko 2,8%;111;-;1;l (1 L);0,79;;;0,79;12;12;MPC na 2.5.2025: 0,79€
Zobene pahuljice mekane;112;-;0,5;g (1kg);0,75;;;1,50;13;13;MPC na 2.5.2025: 0,75€
Banana;113;-;1;kg (1kg);1,19;;;1,19;14;14;MPC na 2.5.2025: 1,19€
Cvjetni med, 450g;114;-;0,45;g (1kg);3,98;;;8,84;15;15;MPC na 2.5.2025: 3,98€
Cimet, mljeveni 45g;115;-;0,045;g (1kg);0,99;;;22,00;16;16;MPC na 2.5.2025: 0,99€
Riža dugozrnata 5% loma;116;-;0,5;g (1kg);0,80;;;1,60;17;17;MPC na 2.5.2025: 0,80€
Grašak, smrznuto;117;-;0,5;g (1kg);0,99;;;1,98;18;18;MPC na 2.5.2025: 0,99€
Vegeta Univerzalni začin, 250g;118;Podravka;0,25;g (1kg);2,29;;;9,16;19;19;MPC na 2.5.2025: 2,29€
Krumpir 2kg;119;-;2;g (1kg);1,69;;;0,85;20;20;MPC na 2.5.2025: 1,69€
Toaletni papir 3-sloja;120;-;1;kom (1 kom);2,59;;;2,59;21;21;MPC na 2.5.2025: 2,59€
Leća SK1;121;-;0,5;g (1kg);0,99;;;1,98;22;22;MPC na 2.5.2025: 0,99€
Koncentrat rajčice;122;-;0,2;g (1kg);1,19;;;5,95;23;23;MPC na 2.5.2025: 1,19€
Mljevena slatka paprika;123;-;0,1;g (1kg);0,99;;;9,90;24;24;MPC na 2.5.2025: 0,99€
BO Kruh bijeli;124;-;0,5;g (1kg);;0,69;0,79;1,38;25;25;MPC na 2.5.2025: 0,79€
Maslac;125;-;0,25;g (1kg);1,99;;;7,96;26;26;MPC na 2.5.2025: 1,99€
"""
