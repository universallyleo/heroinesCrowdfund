<script>
	import favicon from '$lib/assets/favicon.svg?no-inline';
	import faviconPng from '$lib/assets/hcf.png';

	let { children } = $props();
</script>

<svelte:head>
	<link rel="icon" type="image/png" href={faviconPng} />
	<link rel="icon" type="image/svg+xml" sizes="any" href={favicon} />
	<link rel="apple-touch-icon" href={faviconPng} />
</svelte:head>

{@render children()}

<style>
	:root {
		--bg: #f7f7f8;
		--panel: #ffffff;
		--border: #d0d0d5;
		--border-strong: #b0b0b8;
		--text: #222;
		--muted: #666;
		--accent: #3b82f6;
		--font-body:
			Arial, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell,
			'Open Sans', 'Helvetica Neue', sans-serif;
		--font-mono: 'Fira Mono', monospace;

		--weak-hilight: #f8f8f8;
		--bg-emph: #e6e6e6;
		--bg-emph2: #dcdcdc;
		--tb-border-color: #e6e6e6;
	}

	:global(html[data-theme='dark']) {
		color-scheme: dark;
		--bg: #141b25;
		--panel: #202b3b;
		--border: #43536a;
		--border-strong: #586b83;
		--text: #edf3fb;
		--muted: #b7c6d9;
		--accent: #9bc3ff;
		--weak-hilight: #26384d;
		--bg-emph: #2d3d51;
		--bg-emph2: #34465d;
		--tb-border-color: #43536a;
	}

	* {
		box-sizing: border-box;
	}
	:global(body) {
		margin: 0;
		font-family: var(--font-body);
		background: var(--bg);
		color: var(--text);
	}
</style>
