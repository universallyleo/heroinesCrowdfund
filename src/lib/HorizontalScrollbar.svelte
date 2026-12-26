<script>
	let { left, width, max, value, onscroll, mobile = false } = $props();
	let track;
	let dragging = false;
	let dragOffset = 0;
	let thumbWidth = $derived(Math.min(width, Math.max(36, width * width / (width + max))));
	let thumbLeft = $derived(max > 0 ? (width - thumbWidth) * value / max : 0);

	function move(clientX) {
		const rect = track.getBoundingClientRect();
		const travel = rect.width - thumbWidth;
		if (travel > 0) onscroll(Math.max(0, Math.min(max, (clientX - rect.left - dragOffset) / travel * max)));
	}
	function pointerDown(event) {
		if (event.button !== 0) return;
		event.preventDefault();
		const rect = track.getBoundingClientRect();
		const point = event.clientX - rect.left;
		dragOffset = point >= thumbLeft && point <= thumbLeft + thumbWidth ? point - thumbLeft : thumbWidth / 2;
		dragging = true;
		track.setPointerCapture(event.pointerId);
		track.focus();
		move(event.clientX);
	}
	function keyDown(event) {
		const changes = { ArrowLeft: -40, ArrowRight: 40, PageUp: -width, PageDown: width };
		if (event.key === 'Home') onscroll(0);
		else if (event.key === 'End') onscroll(max);
		else if (event.key in changes) onscroll(Math.max(0, Math.min(max, value + changes[event.key])));
		else return;
		event.preventDefault();
	}
</script>

<div class="scrollbar" class:mobile bind:this={track} style:left={left + 'px'} style:width={width + 'px'}
	role="scrollbar" aria-label="表を左右にスクロール" aria-controls="project-table-scroll"
	aria-orientation="horizontal" aria-valuemin="0" aria-valuemax={Math.round(max)} aria-valuenow={Math.round(value)} tabindex="0"
	onpointerdown={pointerDown} onpointermove={(event) => { if (dragging) move(event.clientX); }}
	onpointerup={() => (dragging = false)} onpointercancel={() => (dragging = false)}
	onlostpointercapture={() => (dragging = false)} onkeydown={keyDown}>
	<div class="thumb" style:left={thumbLeft + 'px'} style:width={thumbWidth + 'px'}></div>
</div>

<style>
	.scrollbar { position: fixed; bottom: 0; z-index: 20; box-sizing: border-box; height: 18px; background: var(--head); border: 1px solid var(--line); cursor: pointer; user-select: none; touch-action: none; }
	.thumb { position: absolute; top: 3px; bottom: 3px; border-radius: 6px; background: var(--muted); cursor: grab; }
	.scrollbar:active .thumb { cursor: grabbing; }
	.scrollbar:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
	@media (max-width: 959px) { .scrollbar:not(.mobile) { display: none; } }
</style>
