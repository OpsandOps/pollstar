// ===== Animate result bars on page load =====
document.addEventListener('DOMContentLoaded', () => {
    // Animate progress bars
    const bars = document.querySelectorAll('.result-bar-fill');
    bars.forEach((bar, i) => {
        const target = bar.dataset.width;
        setTimeout(() => {
            bar.style.width = target + '%';
        }, 100 + i * 150);
    });

    // Add hover ripple effect to choice options
    const choices = document.querySelectorAll('.choice-option label');
    choices.forEach(label => {
        label.addEventListener('mouseenter', (e) => {
            label.style.transform = 'translateX(4px)';
        });
        label.addEventListener('mouseleave', () => {
            label.style.transform = 'translateX(0)';
        });
    });

    // Smooth count-up animation for vote numbers
    const voteCounts = document.querySelectorAll('.vote-count');
    voteCounts.forEach(el => {
        const target = parseInt(el.dataset.count, 10);
        animateCount(el, 0, target, 800);
    });

    // Confetti-like celebration when viewing results with a winner
    const winner = document.querySelector('.result-item.winner');
    if (winner) {
        winner.style.position = 'relative';
    }
});

// ===== Count-up animation =====
function animateCount(el, start, end, duration) {
    const range = end - start;
    const startTime = performance.now();

    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        // Ease out cubic
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = Math.round(start + range * eased);
        el.textContent = current;
        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }

    requestAnimationFrame(update);
}

// ===== Vote button loading state =====
function handleSubmit(form) {
    const btn = form.querySelector('.vote-btn');
    if (btn) {
        btn.innerHTML = `
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="animation: spin 1s linear infinite;">
                <path d="M21 12a9 9 0 1 1-6.219-8.56"/>
            </svg>
            Submitting...
        `;
        btn.disabled = true;
        btn.style.opacity = '0.7';
    }
}

// Add spin keyframe dynamically
const style = document.createElement('style');
style.textContent = `@keyframes spin { to { transform: rotate(360deg); } }`;
document.head.appendChild(style);

// ===== Intersection Observer for scroll animations =====
const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.classList.add('visible');
        }
    });
}, { threshold: 0.1 });

document.querySelectorAll('.glass-card, .result-item').forEach(el => {
    observer.observe(el);
});
