// ============================================
// PlaySchool Games - 4 Fun Mini Games!
// ============================================

let currentGame = null;
let currentScore = 0;
let currentStars = 0;

const GAMES = {
    colorMatch: {
        name: 'Color Match',
        title: '🎨 Color Match!',
        colors: [
            {name:'Red',    emoji:'🔴', hex:'#EF4444'},
            {name:'Blue',   emoji:'🔵', hex:'#3B82F6'},
            {name:'Green',  emoji:'🟢', hex:'#10B981'},
            {name:'Yellow', emoji:'🟡', hex:'#F59E0B'},
            {name:'Purple', emoji:'🟣', hex:'#7C3AED'},
            {name:'Orange', emoji:'🟠', hex:'#FF6B35'},
        ]
    },
    countAnimals: {
        name: 'Count Animals',
        title: '🐾 Count Animals!',
        animals: ['🐶','🐱','🐸','🐦','🐠','🐘','🦊','🐧','🐻','🦁']
    },
    abcFun: {
        name: 'ABC Fun',
        title: '🔤 ABC Fun!',
        letters: 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('')
    },
    shapeSorter: {
        name: 'Shape Sorter',
        title: '🔷 Shape Sorter!',
        shapes: [
            {name:'Circle',   emoji:'⭕', alt:['🔵','🟡','🟢']},
            {name:'Square',   emoji:'🟦', alt:['🟥','🟨','🟩']},
            {name:'Triangle', emoji:'🔺', alt:['🔻','▲','△']},
            {name:'Star',     emoji:'⭐', alt:['🌟','✨','💫']},
            {name:'Heart',    emoji:'❤️', alt:['💙','💚','💛']},
        ]
    }
};

// Game state
let gameState = {
    round: 0,
    totalRounds: 6,
    score: 0,
    correct: 0
};

function openGame(gameKey) {
    currentGame = gameKey;
    gameState = { round: 0, totalRounds: 6, score: 0, correct: 0 };
    const modal   = document.getElementById('gameModal');
    const title   = document.getElementById('modalTitle');
    const gameArea= document.getElementById('gameArea');
    const result  = document.getElementById('gameResult');
    modal.classList.add('open');
    title.textContent = GAMES[gameKey].title;
    result.style.display = 'none';
    gameArea.style.display = 'block';
    startGameRound();
}

function closeGame() {
    const modal = document.getElementById('gameModal');
    modal.classList.remove('open');
    currentGame = null;
}

function playAgain() {
    gameState = { round: 0, totalRounds: 6, score: 0, correct: 0 };
    document.getElementById('gameResult').style.display = 'none';
    document.getElementById('gameArea').style.display = 'block';
    startGameRound();
}

function startGameRound() {
    if (!currentGame) return;
    if (gameState.round >= gameState.totalRounds) {
        showResult();
        return;
    }
    gameState.round++;

    const gameArea = document.getElementById('gameArea');
    const progress = `<div class="game-progress">Round ${gameState.round}/${gameState.totalRounds} &nbsp;|&nbsp; ⭐ Score: ${gameState.score}</div>`;

    if (currentGame === 'colorMatch') renderColorMatch(gameArea, progress);
    else if (currentGame === 'countAnimals') renderCountAnimals(gameArea, progress);
    else if (currentGame === 'abcFun') renderAbcFun(gameArea, progress);
    else if (currentGame === 'shapeSorter') renderShapeSorter(gameArea, progress);
}

// ─── COLOR MATCH ─────────────────────────────
function renderColorMatch(gameArea, progress) {
    const colors = GAMES.colorMatch.colors;
    const correct = colors[Math.floor(Math.random() * colors.length)];
    const choices = shuffle([correct, ...getRandomFrom(colors.filter(c => c.name !== correct.name), 3)]);

    gameArea.innerHTML = `
        ${progress}
        <div class="game-question">
            <div class="game-q-text">Tap the <strong style="color:${correct.hex}">${correct.name}</strong> colour!</div>
            <div class="color-target" style="background:${correct.hex};box-shadow:0 0 40px ${correct.hex}66">&nbsp;</div>
        </div>
        <div class="game-choices color-choices">
            ${choices.map(c => `
                <button class="color-btn" style="background:${c.hex}" 
                    onclick="checkAnswer(this, '${c.name}', '${correct.name}')">
                    ${c.emoji}
                </button>
            `).join('')}
        </div>
    `;
}

// ─── COUNT ANIMALS ─────────────────────────────
function renderCountAnimals(gameArea, progress) {
    const animals = GAMES.countAnimals.animals;
    const animal  = animals[Math.floor(Math.random() * animals.length)];
    const count   = Math.floor(Math.random() * 8) + 2; // 2–9
    const wrong1  = count === 1 ? 2 : count - 1;
    const wrong2  = count >= 9 ? count - 2 : count + 1;
    const wrong3  = count <= 2 ? count + 2 : count - 2;
    const choices = shuffle([count, wrong1, wrong2, wrong3]);
    const animalRow = Array(count).fill(animal).join(' ');

    gameArea.innerHTML = `
        ${progress}
        <div class="game-question">
            <div class="game-q-text">How many animals are there? 🐾</div>
            <div class="animal-display">${animalRow}</div>
        </div>
        <div class="game-choices number-choices">
            ${choices.map(n => `
                <button class="number-btn" onclick="checkAnswer(this, '${n}', '${count}')">
                    ${n}
                </button>
            `).join('')}
        </div>
    `;
}

// ─── ABC FUN ─────────────────────────────
function renderAbcFun(gameArea, progress) {
    const letters = GAMES.abcFun.letters;
    const correct = letters[Math.floor(Math.random() * 20)]; // A–T range
    const wrong   = shuffle(letters.filter(l => l !== correct)).slice(0, 3);
    const choices = shuffle([correct, ...wrong]);

    const emojis = { A:'🍎', B:'🍌', C:'🐱', D:'🐶', E:'🐘', F:'🐸', G:'🍇', H:'🏠',
                     I:'🍦', J:'🃏', K:'🔑', L:'🦁', M:'🐭', N:'🔤', O:'🍊', P:'🐧',
                     Q:'👸', R:'🌹', S:'⭐', T:'🌲' };
    const em = emojis[correct] || '🔤';

    gameArea.innerHTML = `
        ${progress}
        <div class="game-question">
            <div class="game-q-text">Which letter is this? ${em}</div>
            <div class="letter-display">${correct}</div>
        </div>
        <div class="game-choices letter-choices">
            ${choices.map(l => `
                <button class="letter-btn" onclick="checkAnswer(this, '${l}', '${correct}')">
                    ${l}
                </button>
            `).join('')}
        </div>
    `;
}

// ─── SHAPE SORTER ─────────────────────────────
function renderShapeSorter(gameArea, progress) {
    const shapes  = GAMES.shapeSorter.shapes;
    const correct = shapes[Math.floor(Math.random() * shapes.length)];
    const wrong   = shuffle(shapes.filter(s => s.name !== correct.name)).slice(0, 3);
    const choices = shuffle([correct, ...wrong]);

    gameArea.innerHTML = `
        ${progress}
        <div class="game-question">
            <div class="game-q-text">Find the <strong>${correct.name}</strong>!</div>
            <div class="shape-display">${correct.emoji}</div>
        </div>
        <div class="game-choices shape-choices">
            ${choices.map(s => `
                <button class="shape-btn" onclick="checkAnswer(this, '${s.name}', '${correct.name}')">
                    <div class="shape-emoji">${s.emoji}</div>
                    <div class="shape-name">${s.name}</div>
                </button>
            `).join('')}
        </div>
    `;
}

// ─── CHECK ANSWER ─────────────────────────────
function checkAnswer(btn, selected, correct) {
    const allBtns = btn.parentElement.querySelectorAll('button');
    allBtns.forEach(b => b.disabled = true);

    if (selected === correct) {
        btn.classList.add('correct-ans');
        gameState.score += 10;
        gameState.correct++;
        btn.innerHTML += ' ✅';
        playSound('correct');
    } else {
        btn.classList.add('wrong-ans');
        btn.innerHTML += ' ❌';
        // Show correct one
        allBtns.forEach(b => {
            if (b.textContent.includes(correct) || b.onclick.toString().includes(`'${correct}'`)) {
                b.classList.add('correct-ans');
            }
        });
        playSound('wrong');
    }

    setTimeout(() => startGameRound(), 1100);
}

// ─── SHOW RESULT ─────────────────────────────
function showResult() {
    const pct   = (gameState.correct / gameState.totalRounds) * 100;
    let stars   = pct >= 90 ? 3 : pct >= 60 ? 2 : pct >= 30 ? 1 : 0;
    let emoji   = stars === 3 ? '🏆' : stars === 2 ? '🌟' : stars === 1 ? '😊' : '😢';
    let title   = stars === 3 ? 'Amazing! You are a Star!' : stars === 2 ? 'Great Job! Well Done!' : stars === 1 ? 'Good Try! Keep Playing!' : 'Keep Trying! You Can Do It!';
    let starsHtml = '⭐'.repeat(stars) + '☆'.repeat(3 - stars);

    document.getElementById('gameArea').style.display   = 'none';
    document.getElementById('gameResult').style.display = 'flex';
    document.getElementById('resultEmoji').textContent  = emoji;
    document.getElementById('resultTitle').textContent  = title;
    document.getElementById('resultStars').textContent  = starsHtml;
    document.getElementById('resultScore').textContent  = `Score: ${gameState.score} | ${gameState.correct}/${gameState.totalRounds} correct`;

    // Save score to server
    const gameName = GAMES[currentGame]?.name || currentGame;
    fetch('/student/game/score', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ game_name: gameName, score: gameState.score, stars: stars })
    }).catch(() => {});
}

// ─── UTILS ─────────────────────────────
function shuffle(arr) {
    const a = [...arr];
    for (let i = a.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
}

function getRandomFrom(arr, n) {
    return shuffle(arr).slice(0, n);
}

function playSound(type) {
    try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.connect(gain);
        gain.connect(ctx.destination);
        if (type === 'correct') {
            osc.frequency.setValueAtTime(523, ctx.currentTime);
            osc.frequency.setValueAtTime(659, ctx.currentTime + 0.1);
            osc.frequency.setValueAtTime(784, ctx.currentTime + 0.2);
        } else {
            osc.frequency.setValueAtTime(300, ctx.currentTime);
            osc.frequency.setValueAtTime(200, ctx.currentTime + 0.15);
        }
        gain.gain.setValueAtTime(0.3, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.4);
        osc.start(ctx.currentTime);
        osc.stop(ctx.currentTime + 0.4);
    } catch(e) {}
}

// Add game styles dynamically
document.addEventListener('DOMContentLoaded', () => {
    const style = document.createElement('style');
    style.textContent = `
        .game-progress { 
            text-align:center; font-weight:700; color:#6B6280; 
            margin-bottom:16px; font-size:14px;
        }
        .game-question { text-align:center; margin-bottom:24px; }
        .game-q-text   { font-size:18px; font-weight:700; margin-bottom:16px; }
        
        .color-target  { 
            width:100px; height:100px; border-radius:50%; 
            margin:0 auto; border:4px solid #fff;
            box-shadow: 0 8px 30px rgba(0,0,0,0.2);
        }
        .color-choices { display:flex; gap:14px; justify-content:center; flex-wrap:wrap; }
        .color-btn { 
            width:80px; height:80px; border-radius:50%; border:4px solid #fff; 
            cursor:pointer; font-size:36px;
            box-shadow:0 4px 15px rgba(0,0,0,0.2);
            transition:transform .15s;
        }
        .color-btn:hover { transform:scale(1.15); }
        
        .animal-display { 
            font-size:36px; line-height:1.4; letter-spacing:2px;
            background:#FFF8F3; border-radius:14px; padding:16px;
            margin-bottom:8px; word-break:break-all;
        }
        .number-choices { display:flex; gap:14px; justify-content:center; flex-wrap:wrap; }
        .number-btn { 
            width:72px; height:72px; border-radius:50%;
            background:linear-gradient(135deg,#7C3AED,#A78BFA);
            border:none; color:#fff; font-size:28px; font-weight:900;
            cursor:pointer; transition:transform .15s;
            font-family:'Baloo 2',cursive;
        }
        .number-btn:hover { transform:scale(1.12); }
        
        .letter-display { 
            font-size:100px; font-family:'Baloo 2',cursive; font-weight:900;
            color:#FF6B35; line-height:1; margin-bottom:8px;
            text-shadow:0 4px 20px rgba(255,107,53,0.3);
        }
        .letter-choices { display:flex; gap:14px; justify-content:center; flex-wrap:wrap; }
        .letter-btn { 
            width:72px; height:72px; border-radius:16px;
            background:linear-gradient(135deg,#FF6B35,#FF8C5A);
            border:none; color:#fff; font-size:30px; font-weight:900;
            cursor:pointer; transition:transform .15s;
            font-family:'Baloo 2',cursive;
        }
        .letter-btn:hover { transform:scale(1.12); }
        
        .shape-display { font-size:80px; margin-bottom:8px; }
        .shape-choices { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
        .shape-btn { 
            padding:16px; border-radius:16px; border:3px solid #F0E8E0;
            background:#fff; cursor:pointer; transition:all .15s;
            display:flex; flex-direction:column; align-items:center; gap:6px;
        }
        .shape-btn:hover { border-color:#7C3AED; transform:scale(1.05); }
        .shape-emoji { font-size:42px; }
        .shape-name  { font-weight:700; font-size:14px; }
        
        .correct-ans { 
            border:4px solid #10B981 !important; 
            box-shadow:0 0 20px rgba(16,185,129,0.4) !important;
            transform:scale(1.1) !important;
        }
        .wrong-ans { 
            border:4px solid #EF4444 !important; opacity:.7;
        }
    `;
    document.head.appendChild(style);
});
