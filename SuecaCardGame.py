"""
Author: Michal Nickel
Last Updated: 09-06-2025
Description: 
A console-based interactive implementation of the card game Sueca. 
Includes AI teammates and opponents, colour-coded UI with tips, 
and the ability to replay the game after finishing.
"""

import random
import time
import os
from termcolor import colored
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

# === CORE DATA STRUCTURES ===
# Using Enums provides type safety and prevents invalid suit/rank values
# This makes the code more robust and easier to debug

class Suit(Enum):
    """Represents the four card suits in Portuguese deck"""
    SPADES = '♠'
    HEARTS = '♥'
    DIAMONDS = '♦'
    CLUBS = '♣'

class Rank(Enum):
    """
    Represents card ranks with their display symbol, playing order, and point values
    Format: (symbol, order_value, points)
    Order determines trick-winning strength, points determine scoring value
    """
    ACE = ('A', 10, 10)      # Highest card, worth 10 points
    SEVEN = ('7', 9, 9)      # Second highest, worth 9 points  
    KING = ('K', 8, 8)       # Third highest, worth 8 points
    JACK = ('J', 7, 7)       # Fourth highest, worth 7 points
    QUEEN = ('Q', 6, 6)      # Fifth highest, worth 6 points
    SIX = ('6', 5, 0)        # Lower cards have no point value
    FIVE = ('5', 4, 0)
    FOUR = ('4', 3, 0)
    THREE = ('3', 2, 0)
    TWO = ('2', 1, 0)        # Lowest card, no points
    
    def __init__(self, symbol: str, order: int, points: int):
        self.symbol = symbol    # What displays on screen
        self.order = order      # Determines which card wins tricks
        self.points = points    # Points awarded for capturing this card

@dataclass
class Card:
    """
    Immutable card representation combining rank and suit
    Uses dataclass for automatic __init__, __eq__, __hash__ methods
    """
    rank: Rank
    suit: Suit
    
    def __str__(self):
        """Display format: suit symbol + rank symbol (e.g., ♠A)"""
        return f"{self.suit.value}{self.rank.symbol}"
    
    def __repr__(self):
        """Same as __str__ for consistent debugging output"""
        return self.__str__()

# === PLAYER MANAGEMENT ===
# Separate Player class handles all player-specific data and operations
# This encapsulation makes it easy to extend with new player types or features

class Player:
    """Represents a single player with their hand, score, and display properties"""
    
    def __init__(self, name: str, color: str = 'white', is_human: bool = False):
        self.name = name
        self.color = color          # Terminal color for display
        self.is_human = is_human    # Determines if player needs input or AI control
        self.hand: List[Card] = []  # Cards currently held
        self.score = 0              # Points accumulated this game
        self.tricks_won = 0         # Number of tricks won (for statistics)
    
    def add_card(self, card: Card):
        """
        Add card to hand and maintain sorted order
        Sorting by suit then rank makes hand easier to read and play
        """
        self.hand.append(card)
        # Sort by suit first, then by rank strength (descending)
        self.hand.sort(key=lambda c: (c.suit.name, -c.rank.order))
    
    def remove_card(self, card: Card) -> bool:
        """
        Remove specified card from hand
        Returns success/failure for error handling
        """
        if card in self.hand:
            self.hand.remove(card)
            return True
        return False
    
    def get_valid_cards(self, lead_suit: Optional[Suit]) -> List[Card]:
        """
        Return cards that can legally be played
        Sueca rule: must follow suit if possible, otherwise any card is valid
        """
        if not lead_suit:
            return self.hand.copy()  # No restrictions when leading
        
        # Check if player has cards of the lead suit
        same_suit = [card for card in self.hand if card.suit == lead_suit]
        return same_suit if same_suit else self.hand.copy()

# === AI STRATEGY SYSTEM ===
# Separate AI class allows for easy strategy modifications and testing
# Static methods avoid state complications and make testing easier

class AIStrategy:
    """Contains logic for computer player decision making"""
    
    @staticmethod
    def choose_card(player: Player, lead_suit: Optional[Suit], 
                   cards_played: List[Card], trump_suit: Optional[Suit] = None) -> Card:
        """
        AI card selection with basic strategic thinking
        Strategy priority: win valuable tricks, lose cheaply when can't win
        """
        valid_cards = player.get_valid_cards(lead_suit)
        
        if not lead_suit:  # Leading the trick
            # Prefer high-value cards when leading to maximize points won
            high_cards = [c for c in valid_cards if c.rank.points >= 7]
            if high_cards:
                return max(high_cards, key=lambda c: c.rank.order)
            # If no high-value cards, play strongest available
            return max(valid_cards, key=lambda c: c.rank.order)
        
        # Following suit - decide whether to try to win or play conservatively
        if lead_suit:
            same_suit_played = [c for c in cards_played if c.suit == lead_suit]
            if same_suit_played:
                # Find the currently winning card
                highest_played = max(same_suit_played, key=lambda c: c.rank.order)
                # Check if we can beat it
                winning_cards = [c for c in valid_cards 
                               if c.suit == lead_suit and c.rank.order > highest_played.rank.order]
                if winning_cards:
                    # Win with lowest possible card to save stronger cards
                    return min(winning_cards, key=lambda c: c.rank.order)
            
            # Can't win, play lowest card to minimize losses
            return min(valid_cards, key=lambda c: c.rank.order)
        
        # Fallback: random choice (shouldn't reach here with proper logic)
        return random.choice(valid_cards)

# === STATISTICS TRACKING ===
# Separate stats class for game history and performance analysis
# Helps players track improvement and adds replay value

class GameStats:
    """Tracks game statistics across multiple plays"""
    
    def __init__(self):
        self.games_played = 0
        self.team1_wins = 0
        self.team2_wins = 0
        self.draws = 0
        self.highest_score = 0
        self.perfect_games = 0  # Games where one team gets all 120 points
    
    def record_game(self, team1_score: int, team2_score: int):
        """Update statistics with completed game results"""
        self.games_played += 1
        self.highest_score = max(self.highest_score, team1_score, team2_score)
        
        if team1_score > team2_score:
            self.team1_wins += 1
        elif team2_score > team1_score:
            self.team2_wins += 1
        else:
            self.draws += 1
        
        # Perfect game (capote) detection
        if team1_score == 120 or team2_score == 120:
            self.perfect_games += 1
    
    def display(self):
        """Show formatted statistics to player"""
        if self.games_played == 0:
            print(colored("📊 No games played yet!", 'yellow'))
            return
        
        print(colored("📊 GAME STATISTICS", 'cyan', attrs=['bold']))
        print(f"Games Played: {self.games_played}")
        print(f"Team 1 Wins: {self.team1_wins} ({self.team1_wins/self.games_played*100:.1f}%)")
        print(f"Team 2 Wins: {self.team2_wins} ({self.team2_wins/self.games_played*100:.1f}%)")
        print(f"Draws: {self.draws}")
        print(f"Highest Score: {self.highest_score}")
        print(f"Perfect Games: {self.perfect_games}")

# === MAIN GAME CLASS ===
# Central game controller that orchestrates all game components
# Contains game state and coordinates player interactions

class SuecaGame:
    """Main game controller handling all game logic and user interaction"""
    
    def __init__(self):
        # Initialize players with distinct colors for better visual separation
        self.players = [
            Player("You", 'green', True),           # Human player in green
            Player("Partner", 'cyan'),              # AI teammate in cyan
            Player("Opponent 1", 'red'),            # AI opponent in red
            Player("Opponent 2", 'magenta')         # AI opponent in magenta
        ]
        
        # Define teams for scoring - Sueca is always played in partnerships
        self.teams = {
            "Team 1": [self.players[0], self.players[1]],  # Human + AI partner
            "Team 2": [self.players[2], self.players[3]]   # Two AI opponents
        }
        
        # Game state variables
        self.current_trick = []         # Cards played in current trick
        self.lead_suit = None          # Suit that must be followed this trick
        self.round_num = 0             # Current trick number (0-9)
        self.turn_order = self.players.copy()  # Order of play (rotates based on trick winner)
        self.stats = GameStats()       # Persistent statistics across games
    
    def clear_screen(self):
        """Clear terminal for better visual presentation"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def create_deck(self) -> List[Card]:
        """
        Create and shuffle a standard 40-card Portuguese deck
        Uses all combinations of suits and ranks, then randomizes order
        """
        deck = []
        for suit in Suit:
            for rank in Rank:
                deck.append(Card(rank, suit))
        random.shuffle(deck)  # Randomise for fair dealing
        return deck
    
    def deal_cards(self):
        """
        Deal 10 cards to each player and reset scores
        Cards are distributed sequentially from shuffled deck
        """
        deck = self.create_deck()
        for i, player in enumerate(self.players):
            player.hand = []      # Clear previous game's cards
            player.score = 0      # Reset score for new game
            player.tricks_won = 0 # Reset trick counter
            # Deal 10 cards to each player
            for j in range(10):
                player.add_card(deck[i * 10 + j])
    
    def display_hand(self, player: Player, show_tips: bool = False):
        """
        Format player's hand for display with color coding
        Green = playable cards, Red = unplayable cards
        Optional tips highlight strategic card values
        """
        if not player.hand:
            return "No cards left"
        
        valid_cards = player.get_valid_cards(self.lead_suit)
        lines = []
        
        for i, card in enumerate(player.hand):
            card_str = str(card)
            
            if show_tips and player.is_human:
                # Strategic highlighting for human player
                if card.rank.points >= 7:  # High value cards (A, 7, K, J)
                    card_str = colored(card_str, 'green', attrs=['bold', 'underline'])
                elif card.rank.points == 0:  # Low value cards (safe to lose)
                    card_str = colored(card_str, 'yellow', attrs=['bold'])
                else:
                    card_str = colored(card_str, 'white', attrs=['bold'])
            else:
                # Legal/illegal play highlighting
                if card in valid_cards:
                    card_str = colored(card_str, 'green', attrs=['bold'])
                else:
                    card_str = colored(card_str, 'red')
            
            # Format with card number for selection
            lines.append(f"{i+1:2d}. {card_str}")
        
        return "  ".join(lines)
    
    def display_scores(self):
        """
        Show current team and individual scores
        Displays both points and tricks won for complete information
        """
        print(colored("\n🎯 CURRENT SCORES", 'yellow', attrs=['bold']))
        
        # Team totals with color coding
        for team_name, team_players in self.teams.items():
            total = sum(p.score for p in team_players)
            tricks = sum(p.tricks_won for p in team_players)
            color = 'green' if team_name == 'Team 1' else 'red'
            print(colored(f"{team_name}: {total} points ({tricks} tricks)", color, attrs=['bold']))
        
        # Individual player breakdown
        print(colored("\n👤 Individual Scores:", 'cyan'))
        for player in self.players:
            print(colored(f"  {player.name}: {player.score} pts ({player.tricks_won} tricks)", 
                         player.color))
    
    def show_rules(self):
        """
        Display comprehensive rules and strategy guide
        Includes basic rules, scoring and strategic tips for better play
        """
        self.clear_screen()
        rules = """
🃏 SUECA RULES & STRATEGY

📋 BASIC RULES:
• 4 players in 2 teams: You & Partner vs Opponents
• Each player gets 10 cards from a 40-card deck
• Players must follow suit if possible
• Highest card of the leading suit wins the trick
• Trick winner leads the next trick

💰 CARD VALUES:
• Ace (A): 10 points    • Seven (7): 9 points
• King (K): 8 points    • Jack (J): 7 points
• Queen (Q): 6 points   • Others: 0 points
• Total deck value: 120 points

🎯 WINNING:
• Team with most points after 10 tricks wins
• Perfect game (capote): Win all 120 points

💡 STRATEGY TIPS:
• Remember which high cards have been played
• Count points to know how many are left
• Communication with partner through card play
• Lead with high cards when you can win tricks
• Save aces and sevens for important moments

🎮 GAME COMMANDS:
• Type card number (1-10) to play
• 'tip' - Show card recommendations
• 'rules' - View these rules
• 'stats' - View game statistics
        """
        print(colored(rules, 'white'))
        input(colored("\nPress Enter to return to game...", 'yellow'))
    
    def get_card_recommendations(self, player: Player) -> Dict[str, List[int]]:
        """
        Analyse current game state and suggest optimal card plays
        Returns indices of good and risky cards for strategic guidance
        """
        valid_cards = player.get_valid_cards(self.lead_suit)
        good_cards = []
        risky_cards = []
        
        for i, card in enumerate(player.hand):
            if card not in valid_cards:
                continue  # Skip unplayable cards
                
            if not self.lead_suit:  # Leading the trick
                if card.rank.points >= 7:  # High value cards are good leads
                    good_cards.append(i)
                elif card.rank.points == 0:  # Low cards are safe/conservative
                    risky_cards.append(i)
            else:  # Following suit
                # Check if we can win the trick
                if len([c for c in self.current_trick if c.suit == self.lead_suit]) > 0:
                    highest_played = max([c for c in self.current_trick if c.suit == self.lead_suit], 
                                       key=lambda c: c.rank.order)
                    if card.suit == self.lead_suit and card.rank.order > highest_played.rank.order:
                        good_cards.append(i)  # Can win the trick
                    elif card.rank.points == 0:
                        risky_cards.append(i)  # Safe low cards
        
        return {'good': good_cards, 'risky': risky_cards}
    
    def play_human_turn(self, player: Player):
        """
        Handle human player's turn with full interface and command processing
        Provides game state display, card selection, and strategic help
        """
        while True:
            self.clear_screen()
            print(colored(f"🃏 Round {self.round_num + 1} - Your Turn", 'cyan', attrs=['bold']))
            
            # Show cards played so far in this trick
            if self.current_trick:
                print("\n🎴 Cards played this trick:")
                for i, (p, card) in enumerate(zip(self.turn_order, self.current_trick)):
                    print(colored(f"  {p.name}: {card}", p.color))
            
            # Display lead suit information
            if self.lead_suit:
                print(colored(f"\n🎯 Lead suit: {self.lead_suit.value}", 'yellow', attrs=['bold']))
            else:
                print(colored("\n🎯 You lead this trick!", 'yellow', attrs=['bold']))
            
            # Show player's current hand
            print(f"\n🃏 Your hand:")
            print(self.display_hand(player))
            
            # Show current game state
            self.display_scores()
            
            # Command prompt
            print(colored("\nCommands: [1-10] play card | 'tip' | 'rules' | 'stats'", 'white'))
            choice = input(colored("Your choice: ", 'green')).strip().lower()
            
            # Process user commands
            if choice == 'tip':
                # Show strategic recommendations
                recommendations = self.get_card_recommendations(player)
                print(colored("\n💡 CARD RECOMMENDATIONS:", 'yellow', attrs=['bold']))
                if recommendations['good']:
                    good_cards = [str(player.hand[i]) for i in recommendations['good']]
                    print(colored(f"  Good plays: {', '.join(good_cards)}", 'green'))
                if recommendations['risky']:
                    risky_cards = [str(player.hand[i]) for i in recommendations['risky']]
                    print(colored(f"  Safe/Low cards: {', '.join(risky_cards)}", 'yellow'))
                if not recommendations['good'] and not recommendations['risky']:
                    print(colored("  All cards are equally viable", 'white'))
                input(colored("\nPress Enter to continue...", 'cyan'))
                continue
            
            elif choice == 'rules':
                # Show rules and return to game
                self.show_rules()
                continue
            
            elif choice == 'stats':
                # Show statistics and return to game
                self.clear_screen()
                self.stats.display()
                input(colored("\nPress Enter to continue...", 'cyan'))
                continue
            
            elif choice.isdigit():
                # Attempt to play selected card
                idx = int(choice) - 1
                if 0 <= idx < len(player.hand):
                    selected_card = player.hand[idx]
                    valid_cards = player.get_valid_cards(self.lead_suit)
                    
                    # Validate card selection against Sueca rules
                    if selected_card not in valid_cards:
                        print(colored(f"❌ Must follow suit {self.lead_suit.value}!", 'red'))
                        time.sleep(2)
                        continue
                    
                    # Clear screen immediately after valid card selection
                    self.clear_screen()
                    
                    # Execute the play
                    player.remove_card(selected_card)
                    self.current_trick.append(selected_card)
                    if not self.lead_suit:
                        self.lead_suit = selected_card.suit
                    
                    print(colored(f"✅ You played: {selected_card}", 'green', attrs=['bold']))
                    time.sleep(2)
                    break
                else:
                    print(colored("❌ Invalid card number!", 'red'))
                    time.sleep(1)
            else:
                print(colored("❌ Invalid command!", 'red'))
                time.sleep(1)
    
    def play_ai_turn(self, player: Player):
        """
        Handle AI player's turn with strategic card selection
        Uses AIStrategy class for decision making
        """
        # Use strategic AI to select best card
        selected_card = AIStrategy.choose_card(player, self.lead_suit, self.current_trick)
        player.remove_card(selected_card)
        self.current_trick.append(selected_card)
        
        # Set lead suit if this is the first card played
        if not self.lead_suit:
            self.lead_suit = selected_card.suit
        
        print(colored(f"→ {player.name} played: {selected_card}", player.color, attrs=['bold']))
        time.sleep(1.5)  # Brief pause for readability
    
    def determine_trick_winner(self) -> Player:
        """
        Determine which player won the current trick
        Winner is player with highest card of the lead suit
        """
        # Find all cards that match the lead suit
        lead_suit_cards = [(i, card) for i, card in enumerate(self.current_trick) 
                          if card.suit == self.lead_suit]
        # Find the highest ranking card among valid cards
        winner_idx = max(lead_suit_cards, key=lambda x: x[1].rank.order)[0]
        return self.turn_order[winner_idx]
    
    def play_trick(self):
        """
        Execute a complete trick (one card from each player)
        Handles turn order, scoring, and winner determination
        """
        # Reset trick state
        self.current_trick = []
        self.lead_suit = None
        
        # Each player plays one card in turn order
        for player in self.turn_order:
            if player.is_human:
                self.play_human_turn(player)
            else:
                self.play_ai_turn(player)
        
        # Determine winner and award points
        winner = self.determine_trick_winner()
        points = sum(card.rank.points for card in self.current_trick)
        winner.score += points
        winner.tricks_won += 1
        
        # Display trick results
        print(colored(f"\n🏆 {winner.name} wins the trick! (+{points} points)", 
                     winner.color, attrs=['bold']))
        
        # Show detailed trick summary
        print(colored("Trick summary:", 'white'))
        for player, card in zip(self.turn_order, self.current_trick):
            symbol = "👑" if player == winner else "  "
            print(colored(f"{symbol} {player.name}: {card} ({card.rank.points} pts)", player.color))
        
        self.display_scores()
        
        # Update turn order - winner leads next trick
        winner_idx = self.turn_order.index(winner)
        self.turn_order = self.turn_order[winner_idx:] + self.turn_order[:winner_idx]
        
        input(colored("\nPress Enter for next trick...", 'cyan'))
    
    def play_game(self):
        """
        Execute a complete game of 10 tricks
        Handles game setup, trick execution, and final scoring
        """
        self.clear_screen()
        print(colored("🎮 WELCOME TO SUECA!", 'cyan', attrs=['bold']))
        print(colored("Teams:", 'white'))
        print(colored("  Team 1: You & Partner", 'green'))
        print(colored("  Team 2: Opponent 1 & Opponent 2", 'red'))
        print(colored("\nType 'rules' anytime to see full rules and strategy tips!", 'yellow'))
        input(colored("\nPress Enter to start the game...", 'cyan'))
        
        # Deal cards and setup game
        self.deal_cards()
        
        # Play all 10 tricks
        for self.round_num in range(10):
            self.play_trick()
        
        # Game over - display final results
        self.clear_screen()
        print(colored("🎉 GAME OVER!", 'cyan', attrs=['bold']))
        self.display_scores()
        
        # Determine winner and special achievements
        team1_score = sum(p.score for p in self.teams["Team 1"])
        team2_score = sum(p.score for p in self.teams["Team 2"])
        
        if team1_score > team2_score:
            print(colored("🏆 TEAM 1 WINS!", 'green', attrs=['bold']))
            if team1_score == 120:
                print(colored("🎊 PERFECT GAME (CAPOTE)!", 'green', attrs=['bold']))
        elif team2_score > team1_score:
            print(colored("🏆 TEAM 2 WINS!", 'red', attrs=['bold']))
            if team2_score == 120:
                print(colored("🎊 PERFECT GAME (CAPOTE)!", 'red', attrs=['bold']))
        else:
            print(colored("🤝 IT'S A DRAW!", 'yellow', attrs=['bold']))
        
        # Record game in statistics
        self.stats.record_game(team1_score, team2_score)
    
    def main_menu(self):
        """
        Main menu loop providing access to all game features
        Simplified interface focusing on core gameplay
        """
        while True:
            self.clear_screen()
            print(colored("🃏 SUECA CARD GAME", 'cyan', attrs=['bold']))
            print(colored("=" * 50, 'cyan'))
            print()
            print(colored("1. 🎮 Play Game", 'white'))
            print(colored("2. 📋 View Rules", 'white'))
            print(colored("3. 📊 View Statistics", 'white'))
            print(colored("4. 🚪 Exit", 'white'))
            print()
            
            choice = input(colored("Select option (1-4): ", 'green')).strip()
            
            if choice == '1':
                self.play_game()
            elif choice == '2':
                self.show_rules()
            elif choice == '3':
                self.clear_screen()
                self.stats.display()
                input(colored("\nPress Enter to continue...", 'cyan'))
            elif choice == '4':
                print(colored("Thanks for playing Sueca! Goodbye! 👋", 'green'))
                break
            else:
                print(colored("Invalid option! Please try again.", 'red'))
                time.sleep(1)

# === MAIN EXECUTION ===
# Entry point that creates game instance and starts main menu
# This pattern allows for easy testing and module imports

if __name__ == "__main__":
    game = SuecaGame()
    game.main_menu()