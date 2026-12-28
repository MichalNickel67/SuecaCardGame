# Sueca

**The Portuguese card game Sueca, played in the terminal**, in English or Polish. You and a computer partner take on two
computer opponents.

![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Terminal](https://img.shields.io/badge/Runs%20in-the%20terminal-333333)
![Languages](https://img.shields.io/badge/Languages-English%20and%20Polish-1f6feb)

<img src="docs/images/game.webp" alt="Round 5: three hearts on the table, six cards in hand, the scores, and a tip to play the ace" width="620">

## How to play

- Four players, two teams, a 40-card deck and ten tricks.
- You have to follow the suit that was led if you can. The highest card of that suit wins the trick, and its winner leads
  the next one.
- An unusual ranking: the **ace** is highest, then the **7**, king, jack and queen.
- The team with the most points after ten tricks wins.

Type a card's number to play it, or `tip` for a suggestion, `rules` for the rules and `stats` for your results so far. Cards you're
allowed to play are shown in green.

## How it's built

- **Suits and ranks are enums and cards are a dataclass**, so each card carries its own strength and points and an invalid
  one can't exist.
- **The computer players** lead with high cards, win a trick with the cheapest card that will do it, and throw away their
  lowest when they can't win.
- **Players, strategy, statistics and the game itself** are separate classes, so each can change without touching the others.
- **The Polish version** has its own file, with every screen and message translated.

## Run it

You need Python 3.7 or newer.

```bash
pip install termcolor
python SuecaCardGame.py      # English
python SuecaCardGamePL.py    # Polish
```

I made it in June 2025. There's a report on how it was designed and tested, in [English](ProjectReport.docx) and
[Polish](RaportProjektu.docx).

## What's next

The trump suit from the full rules, which this version doesn't have yet.
