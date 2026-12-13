// ============================================================
// lesson.js: runs one lesson, one stage at a time.
//
//   1. "intro"    a few sentences about the piece
//   2. "demo"     the board shows how it works, step by step
//   3. "puzzles"  (coming in the next step!)
//
// The words and positions come from lessons.js.
// The board drawing comes from board.js.
// ============================================================

// ---------- State (what we need to remember) ----------

const lesson = LESSONS[0]; // the lesson we're playing (only one for now)
let stage = "intro";       // "intro", "demo" or "puzzles"
let demoStep = 0;          // which demo step we're on
let game = new Chess(lesson.demo.fen);
let lastMove = null;

// The parts of the page we change.
const boardEl = document.getElementById("board");
const titleEl = document.getElementById("lesson-title");
const textEl = document.getElementById("lesson-text");
const nextButton = document.getElementById("next");

// ---------- Drawing ----------

function draw() {
  titleEl.textContent = lesson.piece + " " + lesson.title;

  if (stage === "intro") {
    showText(lesson.intro);
    nextButton.textContent = "Show me ▶";
    drawBoard(boardEl, game, {}, doNothing);
  }

  if (stage === "demo") {
    const step = lesson.demo.steps[demoStep];
    showText([step.say]);
    const isLastStep = demoStep === lesson.demo.steps.length - 1;
    nextButton.textContent = isLastStep ? "Let's practice! ▶" : "Next ▶";
    drawBoard(boardEl, game, {
      lastMove: lastMove,
      dots: step.dots ? legalTargets(game, step.dots) : [],
      spots: step.spots,
    }, doNothing);
  }

  if (stage === "puzzles") {
    showText(["Puzzles are coming in the next step!"]);
    nextButton.textContent = "Watch again";
  }
}

// Put some sentences in the text box, one paragraph each.
function showText(sentences) {
  textEl.innerHTML = "";
  for (const sentence of sentences) {
    const p = document.createElement("p");
    p.textContent = sentence;
    textEl.appendChild(p);
  }
}

// During the intro and demo, tapping the board does nothing.
function doNothing() {}

// ---------- Moving through the lesson ----------

// Do whatever the current demo step says (like moving a piece).
function playDemoStep() {
  const step = lesson.demo.steps[demoStep];
  if (step.move) {
    const from = step.move.slice(0, 2); // "d4d7" → "d4"
    const to = step.move.slice(2, 4);   // "d4d7" → "d7"
    // In a demo we just slide the piece; it doesn't need to be anyone's turn.
    const piece = game.remove(from);
    game.remove(to); // a captured piece disappears
    game.put(piece, to);
    lastMove = { from: from, to: to };
  }
}

function startDemo() {
  stage = "demo";
  demoStep = 0;
  game = new Chess(lesson.demo.fen);
  lastMove = null;
  playDemoStep();
}

nextButton.addEventListener("click", () => {
  if (stage === "intro") {
    startDemo();
  } else if (stage === "demo") {
    if (demoStep < lesson.demo.steps.length - 1) {
      demoStep++;
      playDemoStep();
    } else {
      stage = "puzzles";
    }
  } else if (stage === "puzzles") {
    startDemo(); // "Watch again"
  }
  draw();
});

draw(); // start!
