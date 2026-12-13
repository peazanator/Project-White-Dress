# CLAUDE.md

Claude reads this file at the start of every session. It holds what we're building and how to work together.

This project is built by a parent and their son, who is in 6th grade and learning Claude Code. **Teaching him matters as much as the app itself.**

## What we're building

A chess training web app for 6th graders, built around short lessons.

- Each lesson takes 3 to 5 minutes: a short explanation (a few sentences), a quick demo on the board, then 3 to 5 practice puzzles.
- Start with the basics: how each piece moves, capturing, check, checkmate, castling, promotion. Then simple tactics: forks, pins, mate in one. Then basic opening tips.
- No accounts or logins. Save progress in the browser with `localStorage`, and include a "reset progress" button.
- No ads, no tracking, and no data leaves the device.

## Design for kids

- Fun and colorful, but not babyish. Sixth graders don't want it to feel like it's for little kids.
- Tap a piece, then tap a square to move it. Big buttons. Must work well on a Chromebook, tablet or laptop.
- Short, friendly text. A wrong move gets a hint and another try, never a "wrong!" screen.
- Stars for each lesson, a lesson map that shows progress, and a small celebration when a lesson is done.
- No timers or pressure. Sound effects are optional, with a mute button.

## Tech

- Plain HTML, CSS and JavaScript, simple enough for a 6th grader to read. As few libraries as possible.
- Use chess.js for the chess rules instead of writing them from scratch.
- A small script checks every puzzle: the position is legal, the solution moves are legal, and every "mate in one" really is checkmate. **Run it whenever puzzles change.**
- After each step, say exactly how to open the app in the browser.

## How to work with my son

- Assume he's reading along and sometimes typing. Use plain words a 6th grader would understand. Explain new terms the first time they come up (for example HTML, function, bug, commit).
- Before each step, explain in 2 or 3 sentences what you're about to do and why.
- Work in small steps. After each one, stop, say how to see the change, and **wait for us before moving on**.
- Let him make the fun decisions. Give him 2 or 3 choices for things like colors, a mascot, lesson names and celebration effects.
- After each step, give him one small "your turn" challenge he can ask for in his own words (like "make the board green").
- When something breaks, walk him through how you find and fix the bug.
- Use git, and commit after each step with a clear message. Remind him that commits let us undo mistakes.

## Project notes

Facts about this repo, kept up to date as we go.

- The repo root already holds an earlier project, **Word Guess** (`index.html`, `game.js`, `style.css`, `words.js`). Leave it alone unless asked.
- Work happens on the git branch `claude/youthful-babbage-jm2i6h`.
- The chess app lives in its own `chess/` folder, so Word Guess keeps working.
- The plan (approved): 1. board you can move pieces on, 2. one complete lesson, 3. puzzle checker script, 4. lesson map + saved progress + celebration, 5. the rest of the lessons (basics, tactics, openings), 6. polish (sounds, mute, screen sizes, putting it online).
- chess.js **version 0.12.1** is saved in `chess/lib/chess.js`. It's the newest version that works as a plain `<script>` (newer ones need modules, which break when you double-click `index.html`). It uses snake_case names like `game.in_check()` and `game.game_over()`. The same file also works in Node with `require`, for the puzzle checker.
- Claude works on a cloud computer, so the family opens the app by downloading the branch from GitHub as a ZIP: https://github.com/peazanator/Project-White-Dress/archive/refs/heads/claude/youthful-babbage-jm2i6h.zip, then unzip it and double-click `chess/index.html`. Claude tests changes with Playwright before showing them.
- The family can also play it right in the Claude app: a private artifact page, slug `ed9c1b13-fbcb-42bc-8e76-15e542d1f28a` (https://claude.ai/artifact/WLnMn6U6xPRADhUE2uowvZ). After each step, republish the `chess/` files there with publish_files (same slug, latest version) so the link always shows the newest version.
- Decisions made so far (add more as he picks colors, mascot, names and so on):
  - Board colors: **Ocean** (pale sky blue light squares, deep navy dark squares).
  - Pieces: **classic shapes** (♔♕♖♗♘♙), big and bold with an outline.
  - First lesson (the rook): **Tower Power**.
  - Solving a puzzle: a **pop-up word** ("Nice!", "Boom!", "Sharp!") appears over the board, then fades.
