# 🐱 Catman

A Pacman-style game where a black cat with a red ribbon chases mice 🐭 through a maze and collects grains. Built with Pygame.

**Why this exists:** This is a vibe-coded retro game, made for fun with my kids and as a sandbox for trying different prompting techniques. No grand design doc; we iterated with an AI assistant, tweaked prompts, and kept what felt good. If you’re into that kind of experiment or just want a silly cat-versus-mice maze game, you’re in the right place.

---

## ▶️ Quick start

```bash
pip install pygame
python catman.py
```

**Controls:** 🕹️ Arrow keys. Collect all grains, avoid the mice (or eat them when you’ve got a power grain).

---

## ✨ Project vibe

- **👨‍👩‍👧‍👦 Family project** — Built to play and tinker with together.
- **💬 Prompt playground** — Used to try styles of prompts (precise specs, “make it more chaotic”, “simplify this”, etc.) and see how they change the game.
- **🎲 Low stakes** — No roadmap or polish guarantee. Things might be janky; that’s part of the experiment.

---

## 📁 What’s in here

| Thing | Description |
|-------|-------------|
| `catman.py` | 🎮 Main game (run this). |
| `docs/` | 📋 Feature/spec notes: `requirements.md`, `SPRITE_REQUIREMENTS.md`, `sounds-README.md`. |
| `sounds/` | 🔊 Drop WAVs here for chomp, power-up, death, etc. See `docs/sounds-README.md`. |
| `test/` | 🧪 Tests: run `python test/run_tests.py` from the project root. |

No sound files are included by default—game runs without them. Add your own if you want (see `docs/sounds-README.md`).

---

## 📸 Screenshot

![Catman concept](catman_concept.png)

---

## License

Use it, change it, break it, make it weirder. 🎉 Have fun.
