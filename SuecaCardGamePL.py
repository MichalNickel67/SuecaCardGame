"""
Autor: Michal Nickel
Ostatnia aktualizacja: 09-06-2025
Opis: 
Interaktywna implementacja gry karcianej Sueca w konsoli. 
Zawiera sztuczną inteligencję dla partnerów i przeciwników, kolorowy interfejs z podpowiedziami, 
oraz możliwość ponownej rozgrywki po zakończeniu gry.
"""

import random
import time
import os
from termcolor import colored
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

# === PODSTAWOWE STRUKTURY DANYCH ===
# Użycie Enum zapewnia bezpieczeństwo typów i zapobiega nieprawidłowym wartościom kolorów/figur
# To sprawia, że kod jest bardziej odporny na błędy i łatwiejszy do debugowania

class Kolor(Enum):
    """Reprezentuje cztery kolory kart w portugalskiej talii"""
    PIKI = '♠'
    KIER = '♥'
    KARO = '♦'
    TREFL = '♣'

class Figura(Enum):
    """
    Reprezentuje figury kart z ich symbolem wyświetlania, kolejnością gry i wartościami punktowymi
    Format: (symbol, wartość_kolejności, punkty)
    Kolejność określa siłę wygrywania lew, punkty określają wartość punktową
    """
    AS = ('A', 10, 10)          # Najwyższa karta, warta 10 punktów
    SIEDEM = ('7', 9, 9)        # Druga najwyższa, warta 9 punktów  
    KROL = ('K', 8, 8)          # Trzecia najwyższa, warta 8 punktów
    WALET = ('J', 7, 7)         # Czwarta najwyższa, warta 7 punktów
    DAMA = ('Q', 6, 6)          # Piąta najwyższa, warta 6 punktów
    SZESC = ('6', 5, 0)         # Niższe karty nie mają wartości punktowej
    PIEC = ('5', 4, 0)
    CZTERY = ('4', 3, 0)
    TRZY = ('3', 2, 0)
    DWA = ('2', 1, 0)           # Najniższa karta, bez punktów
    
    def __init__(self, symbol: str, kolejnosc: int, punkty: int):
        self.symbol = symbol        # Co wyświetla się na ekranie
        self.kolejnosc = kolejnosc  # Określa która karta wygrywa lewy
        self.punkty = punkty        # Punkty przyznawane za zdobycie tej karty

@dataclass
class Karta:
    """
    Niezmiennicza reprezentacja karty łącząca figurę i kolor
    Używa dataclass dla automatycznych metod __init__, __eq__, __hash__
    """
    figura: Figura
    kolor: Kolor
    
    def __str__(self):
        """Format wyświetlania: symbol koloru + symbol figury (np. ♠A)"""
        return f"{self.kolor.value}{self.figura.symbol}"
    
    def __repr__(self):
        """To samo co __str__ dla spójnego wyświetlania podczas debugowania"""
        return self.__str__()

# === ZARZĄDZANIE GRACZAMI ===
# Oddzielna klasa Gracz obsługuje wszystkie dane i operacje specyficzne dla gracza
# Ta enkapsulacja ułatwia rozszerzanie o nowe typy graczy lub funkcje

class Gracz:
    """Reprezentuje pojedynczego gracza z jego kartami, wynikiem i właściwościami wyświetlania"""
    
    def __init__(self, imie: str, kolor: str = 'white', czy_czlowiek: bool = False):
        self.imie = imie
        self.kolor = kolor              # Kolor terminala do wyświetlania
        self.czy_czlowiek = czy_czlowiek # Określa czy gracz potrzebuje wprowadzania danych czy kontroli AI
        self.karty: List[Karta] = []    # Karty obecnie w ręku
        self.wynik = 0                  # Punkty zgromadzone w tej grze
        self.wygrane_lewy = 0           # Liczba wygranych lew (do statystyk)
    
    def dodaj_karte(self, karta: Karta):
        """
        Dodaj kartę do ręki i utrzymuj posortowaną kolejność
        Sortowanie według koloru, potem figury ułatwia czytanie i granie
        """
        self.karty.append(karta)
        # Sortuj najpierw według koloru, potem według siły figury (malejąco)
        self.karty.sort(key=lambda k: (k.kolor.name, -k.figura.kolejnosc))
    
    def usun_karte(self, karta: Karta) -> bool:
        """
        Usuń określoną kartę z ręki
        Zwraca sukces/porażkę do obsługi błędów
        """
        if karta in self.karty:
            self.karty.remove(karta)
            return True
        return False
    
    def pobierz_dozwolone_karty(self, kolor_wiodacy: Optional[Kolor]) -> List[Karta]:
        """
        Zwróć karty, które można legalnie zagrać
        Zasada Sueca: trzeba dołożyć do koloru jeśli to możliwe, inaczej każda karta jest dozwolona
        """
        if not kolor_wiodacy:
            return self.karty.copy()  # Brak ograniczeń przy rozpoczynaniu lewy
        
        # Sprawdź czy gracz ma karty wiodącego koloru
        ten_sam_kolor = [karta for karta in self.karty if karta.kolor == kolor_wiodacy]
        return ten_sam_kolor if ten_sam_kolor else self.karty.copy()

# === SYSTEM STRATEGII AI ===
# Oddzielna klasa AI pozwala na łatwe modyfikacje strategii i testowanie
# Metody statyczne unikają komplikacji ze stanem i ułatwiają testowanie

class StrategiaAI:
    """Zawiera logikę podejmowania decyzji przez gracza komputerowego"""
    
    @staticmethod
    def wybierz_karte(gracz: Gracz, kolor_wiodacy: Optional[Kolor], 
                     zagrane_karty: List[Karta], kolor_atutowy: Optional[Kolor] = None) -> Karta:
        """
        Wybór karty przez AI z podstawowym myśleniem strategicznym
        Priorytet strategii: wygrywaj wartościowe lewy, przegrywaj tanio gdy nie można wygrać
        """
        dozwolone_karty = gracz.pobierz_dozwolone_karty(kolor_wiodacy)
        
        if not kolor_wiodacy:  # Rozpoczynanie lewy
            # Preferuj karty o wysokiej wartości przy rozpoczynaniu, aby zmaksymalizować wygrane punkty
            wysokie_karty = [k for k in dozwolone_karty if k.figura.punkty >= 7]
            if wysokie_karty:
                return max(wysokie_karty, key=lambda k: k.figura.kolejnosc)
            # Jeśli brak kart o wysokiej wartości, graj najsilniejszą dostępną
            return max(dozwolone_karty, key=lambda k: k.figura.kolejnosc)
        
        # Dołączanie do koloru - decyduj czy próbować wygrać czy grać zachowawczo
        if kolor_wiodacy:
            zagrane_tego_koloru = [k for k in zagrane_karty if k.kolor == kolor_wiodacy]
            if zagrane_tego_koloru:
                # Znajdź obecnie wygrywającą kartę
                najwyzsza_zagrana = max(zagrane_tego_koloru, key=lambda k: k.figura.kolejnosc)
                # Sprawdź czy możemy ją pobić
                wygrywajace_karty = [k for k in dozwolone_karty 
                                   if k.kolor == kolor_wiodacy and k.figura.kolejnosc > najwyzsza_zagrana.figura.kolejnosc]
                if wygrywajace_karty:
                    # Wygrywaj najniższą możliwą kartą, aby oszczędzić silniejsze karty
                    return min(wygrywajace_karty, key=lambda k: k.figura.kolejnosc)
            
            # Nie można wygrać, graj najniższą kartą, aby zminimalizować straty
            return min(dozwolone_karty, key=lambda k: k.figura.kolejnosc)
        
        # Plan awaryjny: losowy wybór (nie powinno się tu dotrzeć przy właściwej logice)
        return random.choice(dozwolone_karty)

# === ŚLEDZENIE STATYSTYK ===
# Oddzielna klasa statystyk dla historii gry i analizy wydajności
# Pomaga graczom śledzić postęp i dodaje wartość powtórnej rozgrywki

class StatystykiGry:
    """Śledzi statystyki gry przez wiele rozgrywek"""
    
    def __init__(self):
        self.rozegrane_gry = 0
        self.wygrane_druzyna1 = 0
        self.wygrane_druzyna2 = 0
        self.remisy = 0
        self.najwyzszy_wynik = 0
        self.doskonale_gry = 0  # Gry gdzie jedna drużyna zdobywa wszystkie 120 punktów
    
    def zapisz_gre(self, wynik_druzyna1: int, wynik_druzyna2: int):
        """Aktualizuj statystyki z wynikami ukończonej gry"""
        self.rozegrane_gry += 1
        self.najwyzszy_wynik = max(self.najwyzszy_wynik, wynik_druzyna1, wynik_druzyna2)
        
        if wynik_druzyna1 > wynik_druzyna2:
            self.wygrane_druzyna1 += 1
        elif wynik_druzyna2 > wynik_druzyna1:
            self.wygrane_druzyna2 += 1
        else:
            self.remisy += 1
        
        # Wykrywanie doskonałej gry (capote)
        if wynik_druzyna1 == 120 or wynik_druzyna2 == 120:
            self.doskonale_gry += 1
    
    def wyswietl(self):
        """Pokaż sformatowane statystyki graczowi"""
        if self.rozegrane_gry == 0:
            print(colored("📊 Nie rozegrano jeszcze żadnych gier!", 'yellow'))
            return
        
        print(colored("📊 STATYSTYKI GRY", 'cyan', attrs=['bold']))
        print(f"Rozegrane gry: {self.rozegrane_gry}")
        print(f"Wygrane Drużyny 1: {self.wygrane_druzyna1} ({self.wygrane_druzyna1/self.rozegrane_gry*100:.1f}%)")
        print(f"Wygrane Drużyny 2: {self.wygrane_druzyna2} ({self.wygrane_druzyna2/self.rozegrane_gry*100:.1f}%)")
        print(f"Remisy: {self.remisy}")
        print(f"Najwyższy wynik: {self.najwyzszy_wynik}")
        print(f"Doskonałe gry: {self.doskonale_gry}")

# === GŁÓWNA KLASA GRY ===
# Centralny kontroler gry, który organizuje wszystkie komponenty gry
# Zawiera stan gry i koordynuje interakcje graczy

class GraSueca:
    """Główny kontroler gry obsługujący całą logikę gry i interakcję z użytkownikiem"""
    
    def __init__(self):
        # Zainicjalizuj graczy z odrębnymi kolorami dla lepszego rozróżnienia wizualnego
        self.gracze = [
            Gracz("Ty", 'green', True),              # Gracz ludzki w kolorze zielonym
            Gracz("Partner", 'cyan'),                # AI partner w kolorze cyjan
            Gracz("Przeciwnik 1", 'red'),            # AI przeciwnik w kolorze czerwonym
            Gracz("Przeciwnik 2", 'magenta')         # AI przeciwnik w kolorze magenta
        ]
        
        # Zdefiniuj drużyny do punktacji - Sueca zawsze gra się w parach
        self.druzyny = {
            "Drużyna 1": [self.gracze[0], self.gracze[1]],  # Człowiek + AI partner
            "Drużyna 2": [self.gracze[2], self.gracze[3]]   # Dwóch AI przeciwników
        }
        
        # Zmienne stanu gry
        self.biezaca_lewa = []          # Karty zagrane w bieżącej lewie
        self.kolor_wiodacy = None       # Kolor, który trzeba dołożyć w tej lewie
        self.numer_rundy = 0            # Bieżący numer lewy (0-9)
        self.kolejnosc_tur = self.gracze.copy()  # Kolejność gry (rotuje w zależności od zwycięzcy lewy)
        self.statystyki = StatystykiGry()        # Trwałe statystyki między grami
    
    def wyczysc_ekran(self):
        """Wyczyść terminal dla lepszej prezentacji wizualnej"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def stworz_talie(self) -> List[Karta]:
        """
        Stwórz i przetasuj standardową 40-kartową portugalską talię
        Używa wszystkich kombinacji kolorów i figur, potem randomizuje kolejność
        """
        talia = []
        for kolor in Kolor:
            for figura in Figura:
                talia.append(Karta(figura, kolor))
        random.shuffle(talia)  # Randomizuj dla sprawiedliwego rozdania
        return talia
    
    def rozdaj_karty(self):
        """
        Rozdaj 10 kart każdemu graczowi i zresetuj wyniki
        Karty są rozdzielane sekwencyjnie z przetasowanej talii
        """
        talia = self.stworz_talie()
        for i, gracz in enumerate(self.gracze):
            gracz.karty = []         # Wyczyść karty z poprzedniej gry
            gracz.wynik = 0          # Zresetuj wynik dla nowej gry
            gracz.wygrane_lewy = 0   # Zresetuj licznik lew
            # Rozdaj 10 kart każdemu graczowi
            for j in range(10):
                gracz.dodaj_karte(talia[i * 10 + j])
    
    def wyswietl_reke(self, gracz: Gracz, pokaz_podpowiedzi: bool = False):
        """
        Sformatuj rękę gracza do wyświetlania z kodowaniem kolorami
        Zielony = karty do zagrania, Czerwony = karty nie do zagrania
        Opcjonalne podpowiedzi podkreślają strategiczne wartości kart
        """
        if not gracz.karty:
            return "Brak kart"
        
        dozwolone_karty = gracz.pobierz_dozwolone_karty(self.kolor_wiodacy)
        linie = []
        
        for i, karta in enumerate(gracz.karty):
            karta_str = str(karta)
            
            if pokaz_podpowiedzi and gracz.czy_czlowiek:
                # Strategiczne podkreślanie dla gracza ludzkiego
                if karta.figura.punkty >= 7:  # Karty o wysokiej wartości (A, 7, K, J)
                    karta_str = colored(karta_str, 'green', attrs=['bold', 'underline'])
                elif karta.figura.punkty == 0:  # Karty o niskiej wartości (bezpieczne do przegrania)
                    karta_str = colored(karta_str, 'yellow', attrs=['bold'])
                else:
                    karta_str = colored(karta_str, 'white', attrs=['bold'])
            else:
                # Podkreślanie legalności/nielegalności zagrania
                if karta in dozwolone_karty:
                    karta_str = colored(karta_str, 'green', attrs=['bold'])
                else:
                    karta_str = colored(karta_str, 'red')
            
            # Format z numerem karty do wyboru
            linie.append(f"{i+1:2d}. {karta_str}")
        
        return "  ".join(linie)
    
    def wyswietl_wyniki(self):
        """
        Pokaż bieżące wyniki drużynowe i indywidualne
        Wyświetla zarówno punkty jak i wygrane lewy dla pełnej informacji
        """
        print(colored("\n🎯 BIEŻĄCE WYNIKI", 'yellow', attrs=['bold']))
        
        # Sumy drużynowe z kodowaniem kolorami
        for nazwa_druzyny, gracze_druzyny in self.druzyny.items():
            suma = sum(g.wynik for g in gracze_druzyny)
            lewy = sum(g.wygrane_lewy for g in gracze_druzyny)
            kolor = 'green' if nazwa_druzyny == 'Drużyna 1' else 'red'
            print(colored(f"{nazwa_druzyny}: {suma} punktów ({lewy} lew)", kolor, attrs=['bold']))
        
        # Podział na indywidualnych graczy
        print(colored("\n👤 Wyniki indywidualne:", 'cyan'))
        for gracz in self.gracze:
            print(colored(f"  {gracz.imie}: {gracz.wynik} pkt ({gracz.wygrane_lewy} lew)", 
                         gracz.kolor))
    
    def pokaz_zasady(self):
        """
        Wyświetl kompleksowe zasady i przewodnik strategiczny
        Zawiera podstawowe zasady, punktację i porady strategiczne dla lepszej gry
        """
        self.wyczysc_ekran()
        zasady = """
🃏 ZASADY I STRATEGIA SUECA

📋 PODSTAWOWE ZASADY:
• 4 graczy w 2 drużynach: Ty i Partner przeciwko Przeciwnikom
• Każdy gracz otrzymuje 10 kart z 40-kartowej talii
• Gracze muszą dołożyć do koloru jeśli to możliwe
• Najwyższa karta wiodącego koloru wygrywa lewę
• Zwycięzca lewy rozpoczyna następną lewę

💰 WARTOŚCI KART:
• As (A): 10 punktów      • Siódemka (7): 9 punktów
• Król (K): 8 punktów     • Walet (J): 7 punktów
• Dama (Q): 6 punktów     • Pozostałe: 0 punktów
• Całkowita wartość talii: 120 punktów

🎯 WYGRYWANIE:
• Drużyna z największą liczbą punktów po 10 lewach wygrywa
• Doskonała gra (capote): Wygraj wszystkie 120 punktów

💡 PORADY STRATEGICZNE:
• Pamiętaj które wysokie karty zostały zagrane
• Licz punkty, aby wiedzieć ile zostało
• Komunikacja z partnerem przez sposób gry kartami
• Rozpoczynaj wysokimi kartami gdy możesz wygrać lewy
• Oszczędzaj asy i siódemki na ważne momenty

🎮 KOMENDY GRY:
• Wpisz numer karty (1-10) aby zagrać
• 'podpowiedz' - Pokaż rekomendacje kart
• 'zasady' - Zobacz te zasady
• 'statystyki' - Zobacz statystyki gry
        """
        print(colored(zasady, 'white'))
        input(colored("\nNaciśnij Enter, aby wrócić do gry...", 'yellow'))
    
    def pobierz_rekomendacje_kart(self, gracz: Gracz) -> Dict[str, List[int]]:
        """
        Przeanalizuj bieżący stan gry i zasugeruj optymalne zagrania
        Zwraca indeksy dobrych i ryzykownych kart dla wskazówek strategicznych
        """
        dozwolone_karty = gracz.pobierz_dozwolone_karty(self.kolor_wiodacy)
        dobre_karty = []
        ryzykowne_karty = []
        
        for i, karta in enumerate(gracz.karty):
            if karta not in dozwolone_karty:
                continue  # Pomiń karty nie do zagrania
                
            if not self.kolor_wiodacy:  # Rozpoczynanie lewy
                if karta.figura.punkty >= 7:  # Karty o wysokiej wartości to dobre rozpoczęcia
                    dobre_karty.append(i)
                elif karta.figura.punkty == 0:  # Niskie karty są bezpieczne/zachowawcze
                    ryzykowne_karty.append(i)
            else:  # Dołączanie do koloru
                # Sprawdź czy możemy wygrać lewę
                if len([k for k in self.biezaca_lewa if k.kolor == self.kolor_wiodacy]) > 0:
                    najwyzsza_zagrana = max([k for k in self.biezaca_lewa if k.kolor == self.kolor_wiodacy], 
                                          key=lambda k: k.figura.kolejnosc)
                    if karta.kolor == self.kolor_wiodacy and karta.figura.kolejnosc > najwyzsza_zagrana.figura.kolejnosc:
                        dobre_karty.append(i)  # Można wygrać lewę
                    elif karta.figura.punkty == 0:
                        ryzykowne_karty.append(i)  # Bezpieczne niskie karty
        
        return {'dobre': dobre_karty, 'ryzykowne': ryzykowne_karty}
    
    def graj_ture_czlowieka(self, gracz: Gracz):
        """
        Obsłuż turę gracza ludzkiego z pełnym interfejsem i przetwarzaniem komend
        Zapewnia wyświetlanie stanu gry, wybór kart i pomoc strategiczną
        """
        while True:
            self.wyczysc_ekran()
            print(colored(f"🃏 Runda {self.numer_rundy + 1} - Twoja tura", 'cyan', attrs=['bold']))
            
            # Pokaż karty zagrane dotychczas w tej lewie
            if self.biezaca_lewa:
                print("\n🎴 Karty zagrane w tej lewie:")
                for i, (g, karta) in enumerate(zip(self.kolejnosc_tur, self.biezaca_lewa)):
                    print(colored(f"  {g.imie}: {karta}", g.kolor))
            
            # Wyświetl informację o kolorze wiodącym
            if self.kolor_wiodacy:
                print(colored(f"\n🎯 Kolor wiodący: {self.kolor_wiodacy.value}", 'yellow', attrs=['bold']))
            else:
                print(colored("\n🎯 Ty rozpoczynasz tę lewę!", 'yellow', attrs=['bold']))
            
            # Pokaż bieżącą rękę gracza
            print(f"\n🃏 Twoje karty:")
            print(self.wyswietl_reke(gracz))
            
            # Pokaż bieżący stan gry
            self.wyswietl_wyniki()
            
            # Wiersz komend
            print(colored("\nKomendy: [1-10] zagraj kartę | 'podpowiedz' | 'zasady' | 'statystyki'", 'white'))
            wybor = input(colored("Twój wybór: ", 'green')).strip().lower()
            
            # Przetwórz komendy użytkownika
            if wybor == 'podpowiedz':
                # Pokaż rekomendacje strategiczne
                rekomendacje = self.pobierz_rekomendacje_kart(gracz)
                print(colored("\n💡 REKOMENDACJE KART:", 'yellow', attrs=['bold']))
                if rekomendacje['dobre']:
                    dobre_karty = [str(gracz.karty[i]) for i in rekomendacje['dobre']]
                    print(colored(f"  Dobre zagrania: {', '.join(dobre_karty)}", 'green'))
                if rekomendacje['ryzykowne']:
                    ryzykowne_karty = [str(gracz.karty[i]) for i in rekomendacje['ryzykowne']]
                    print(colored(f"  Bezpieczne/niskie karty: {', '.join(ryzykowne_karty)}", 'yellow'))
                if not rekomendacje['dobre'] and not rekomendacje['ryzykowne']:
                    print(colored("  Wszystkie karty są równie dobre", 'white'))
                input(colored("\nNaciśnij Enter, aby kontynuować...", 'cyan'))
                continue
            
            elif wybor == 'zasady':
                # Pokaż zasady i wróć do gry
                self.pokaz_zasady()
                continue
            
            elif wybor == 'statystyki':
                # Pokaż statystyki i wróć do gry
                self.wyczysc_ekran()
                self.statystyki.wyswietl()
                input(colored("\nNaciśnij Enter, aby kontynuować...", 'cyan'))
                continue
            
            elif wybor.isdigit():
                # Próbuj zagrać wybraną kartę
                indeks = int(wybor) - 1
                if 0 <= indeks < len(gracz.karty):
                    wybrana_karta = gracz.karty[indeks]
                    dozwolone_karty = gracz.pobierz_dozwolone_karty(self.kolor_wiodacy)
                    
                    # Waliduj wybór karty zgodnie z zasadami Sueca
                    if wybrana_karta not in dozwolone_karty:
                        print(colored(f"❌ Musisz dołożyć do koloru {self.kolor_wiodacy.value}!", 'red'))
                        time.sleep(2)
                        continue
                    
                    # Wyczyść ekran natychmiast po prawidłowym wyborze karty
                    self.wyczysc_ekran()
                    
                    # Wykonaj zagranie
                    gracz.usun_karte(wybrana_karta)
                    self.biezaca_lewa.append(wybrana_karta)
                    if not self.kolor_wiodacy:
                        self.kolor_wiodacy = wybrana_karta.kolor
                    
                    print(colored(f"✅ Zagrałeś: {wybrana_karta}", 'green', attrs=['bold']))
                    time.sleep(2)
                    break
                else:
                    print(colored("❌ Nieprawidłowy numer karty!", 'red'))
                    time.sleep(1)
            else:
                print(colored("❌ Nieprawidłowa komenda!", 'red'))
                time.sleep(1)
    
    def graj_ture_ai(self, gracz: Gracz):
        """
        Obsłuż turę gracza AI ze strategicznym wyborem kart
        Używa klasy StrategiaAI do podejmowania decyzji
        """
        # Użyj strategicznego AI do wyboru najlepszej karty
        wybrana_karta = StrategiaAI.wybierz_karte(gracz, self.kolor_wiodacy, self.biezaca_lewa)
        gracz.usun_karte(wybrana_karta)
        self.biezaca_lewa.append(wybrana_karta)
        
        # Ustaw kolor wiodący jeśli to pierwsza zagrana karta
        if not self.kolor_wiodacy:
            self.kolor_wiodacy = wybrana_karta.kolor
        
        print(colored(f"→ {gracz.imie} zagrał: {wybrana_karta}", gracz.kolor, attrs=['bold']))
        time.sleep(1.5)  # Krótka pauza dla czytelności
    
    def okresl_zwyciezce_lewy(self) -> Gracz:
        """
        Określ który gracz wygrał bieżącą lewę
        Zwycięzca to gracz z najwyższą kartą koloru wiodącego
        """
        # Znajdź wszystkie karty pasujące do koloru wiodącego
        karty_koloru_wiodacego = [(i, karta) for i, karta in enumerate(self.biezaca_lewa) 
                                if karta.kolor == self.kolor_wiodacy]
        # Znajdź kartę o najwyższej randze wśród prawidłowych kart
        indeks_zwyciezcy = max(karty_koloru_wiodacego, key=lambda x: x[1].figura.kolejnosc)[0]
        return self.kolejnosc_tur[indeks_zwyciezcy]
    
    def graj_lewe(self):
        """
        Wykonaj kompletną lewę (jedna karta od każdego gracza)
        Obsługuje kolejność tur, punktację i określanie zwycięzcy
        """
        # Zresetuj stan lewy
        self.biezaca_lewa = []
        self.kolor_wiodacy = None
        
        # Każdy gracz gra jedną kartę w kolejności tur
        for gracz in self.kolejnosc_tur:
            if gracz.czy_czlowiek:
                self.graj_ture_czlowieka(gracz)
            else:
                self.graj_ture_ai(gracz)
        
        # Określ zwycięzcę i przyznaj punkty
        zwyciezca = self.okresl_zwyciezce_lewy()
        punkty = sum(karta.figura.punkty for karta in self.biezaca_lewa)
        zwyciezca.wynik += punkty
        zwyciezca.wygrane_lewy += 1
        
        # Wyświetl wyniki lewy
        print(colored(f"\n🏆 {zwyciezca.imie} wygrywa lewę! (+{punkty} punktów)", 
                     zwyciezca.kolor, attrs=['bold']))
        
        # Pokaż szczegółowe podsumowanie lewy
        print(colored("Podsumowanie lewy:", 'white'))
        for gracz, karta in zip(self.kolejnosc_tur, self.biezaca_lewa):
            symbol = "👑" if gracz == zwyciezca else "  "
            print(colored(f"{symbol} {gracz.imie}: {karta} ({karta.figura.punkty} pkt)", gracz.kolor))
        
        self.wyswietl_wyniki()
        
        # Aktualizuj kolejność tur - zwycięzca rozpoczyna następną lewę
        indeks_zwyciezcy = self.kolejnosc_tur.index(zwyciezca)
        self.kolejnosc_tur = self.kolejnosc_tur[indeks_zwyciezcy:] + self.kolejnosc_tur[:indeks_zwyciezcy]
        
        input(colored("\nNaciśnij Enter dla następnej lewy...", 'cyan'))
    
    def graj_gre(self):
        """
        Wykonaj kompletną grę 10 lew
        Obsługuje konfigurację gry, wykonywanie lew i końcową punktację
        """
        self.wyczysc_ekran()
        print(colored("🎮 WITAMY W SUECA!", 'cyan', attrs=['bold']))
        print(colored("Drużyny:", 'white'))
        print(colored("  Drużyna 1: Ty i Partner", 'green'))
        print(colored("  Drużyna 2: Przeciwnik 1 i Przeciwnik 2", 'red'))
        print(colored("\nWpisz 'zasady' w dowolnym momencie, aby zobaczyć pełne zasady i porady strategiczne!", 'yellow'))
        input(colored("\nNaciśnij Enter, aby rozpocząć grę...", 'cyan'))
        
        # Rozdaj karty i przygotuj grę
        self.rozdaj_karty()
        
        # Graj wszystkie 10 lew
        for self.numer_rundy in range(10):
            self.graj_lewe()
        
        # Koniec gry - wyświetl końcowe wyniki
        self.wyczysc_ekran()
        print(colored("🎉 KONIEC GRY!", 'cyan', attrs=['bold']))
        self.wyswietl_wyniki()
        
        # Określ zwycięzcę i specjalne osiągnięcia
        wynik_druzyna1 = sum(g.wynik for g in self.druzyny["Drużyna 1"])
        wynik_druzyna2 = sum(g.wynik for g in self.druzyny["Drużyna 2"])
        
        if wynik_druzyna1 > wynik_druzyna2:
            print(colored("🏆 DRUŻYNA 1 WYGRYWA!", 'green', attrs=['bold']))
            if wynik_druzyna1 == 120:
                print(colored("🎊 DOSKONAŁA GRA (CAPOTE)!", 'green', attrs=['bold']))
        elif wynik_druzyna2 > wynik_druzyna1:
            print(colored("🏆 DRUŻYNA 2 WYGRYWA!", 'red', attrs=['bold']))
            if wynik_druzyna2 == 120:
                print(colored("🎊 DOSKONAŁA GRA (CAPOTE)!", 'red', attrs=['bold']))
        else:
            print(colored("🤝 REMIS!", 'yellow', attrs=['bold']))
        
        # Zapisz grę w statystykach
        self.statystyki.zapisz_gre(wynik_druzyna1, wynik_druzyna2)
    
    def menu_glowne(self):
        """
        Główna pętla menu zapewniająca dostęp do wszystkich funkcji gry
        Uproszczony interfejs skupiający się na podstawowej rozgrywce
        """
        while True:
            self.wyczysc_ekran()
            print(colored("🃏 GRA KARCIANA SUECA", 'cyan', attrs=['bold']))
            print(colored("=" * 50, 'cyan'))
            print()
            print(colored("1. 🎮 Graj", 'white'))
            print(colored("2. 📋 Zobacz zasady", 'white'))
            print(colored("3. 📊 Zobacz statystyki", 'white'))
            print(colored("4. 🚪 Wyjście", 'white'))
            print()
            
            wybor = input(colored("Wybierz opcję (1-4): ", 'green')).strip()
            
            if wybor == '1':
                self.graj_gre()
            elif wybor == '2':
                self.pokaz_zasady()
            elif wybor == '3':
                self.wyczysc_ekran()
                self.statystyki.wyswietl()
                input(colored("\nNaciśnij Enter, aby kontynuować...", 'cyan'))
            elif wybor == '4':
                print(colored("Dziękujemy za grę w Sueca! Do widzenia! 👋", 'green'))
                break
            else:
                print(colored("Nieprawidłowa opcja! Spróbuj ponownie.", 'red'))
                time.sleep(1)

# === GŁÓWNE WYKONANIE ===
# Punkt wejścia, który tworzy instancję gry i uruchamia główne menu
# Ten wzorzec pozwala na łatwe testowanie i importowanie modułów

if __name__ == "__main__":
    gra = GraSueca()
    gra.menu_glowne()