// Restores a reader's pick of dark before first paint, so the page does not
// flash the light default first. A plain script in <head> because the CSP
// allows no inline one. The key and the logic are lib/app/theme.ts's.
try {
	var theme = localStorage.getItem('money-csv:theme');
	if (theme === 'dark') document.documentElement.dataset.theme = theme;
} catch {
	// No storage: the light default stands.
}

// A laptop's screen gets a larger root size (tokens.css, `data-screen`): the
// same 14px reads smaller on it, and no browser API gives a screen's size in
// inches. A sharp (2x) screen driven by a fine pointer, 1200-1800 CSS px on
// its long side, is a laptop's: phones and tablets point coarsely, a 4K
// monitor at 150% is wider, a 5K display at 2x wider still. Asked again when
// the pixel density changes, which is the window moving to another screen.
function fitScreen() {
	try {
		var longSide = Math.max(screen.width, screen.height);
		var laptop =
			devicePixelRatio >= 2 &&
			longSide >= 1200 &&
			longSide <= 1800 &&
			matchMedia('(pointer: fine)').matches;
		if (laptop) document.documentElement.dataset.screen = 'laptop';
		else delete document.documentElement.dataset.screen;
		matchMedia('(resolution: ' + devicePixelRatio + 'dppx)').addEventListener('change', fitScreen, {
			once: true
		});
	} catch {
		// An old engine: the desk size stands.
	}
}
fitScreen();
