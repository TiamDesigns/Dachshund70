<script lang="ts">
  import {
    DOG_ACCENTS,
    DOG_COATS,
    DOG_HEAD_ACCESSORIES,
    DOG_NECK_ACCESSORIES,
    DOG_PATTERNS,
    shuffleDogStyle,
  } from "../dog.ts";
  import { dogStore } from "../dog-state.svelte.ts";
  import Dachshund from "./Dachshund.svelte";

  let { boardId }: { boardId: string } = $props();

  let pose = $state<"trot" | "run" | "sleep">("trot");
  const style = $derived(dogStore.get(boardId));
</script>

<section class="group" aria-labelledby="dog-customizer-title">
  <div class="head-bar">
    <div>
      <h2 id="dog-customizer-title">Your Dachshund</h2>
      <p class="subtitle">Pick your companion’s coat, markings and accessories.</p>
    </div>
    <div class="head-actions">
      <div class="pill-list" role="radiogroup" aria-label="Preview pose">
        {#each [
          ["trot", "Trot"],
          ["run", "Run"],
          ["sleep", "Nap"],
        ] as const as [id, label] (id)}
          <button
            type="button"
            class="pill"
            class:active={pose === id}
            aria-checked={pose === id}
            role="radio"
            onclick={() => (pose = id)}
          >
            {label}
          </button>
        {/each}
      </div>
      <button class="btn small" onclick={() => dogStore.set(boardId, shuffleDogStyle(style))}>
        Shuffle
      </button>
    </div>
  </div>

  <div class="customizer">
    <div class="stage">
      <Dachshund width={178} {style} {pose} />
    </div>

    <div class="controls">
      <div class="pick-row">
        <span class="pick-label">Coat</span>
        <div class="swatch-list" role="radiogroup" aria-label="Coat colour">
          {#each DOG_COATS as coat (coat.id)}
            <button
              type="button"
              class="swatch-dot"
              class:active={style.coatId === coat.id}
              style="--dot: {coat.coat}"
              title={coat.name}
              aria-label={coat.name}
              aria-checked={style.coatId === coat.id}
              role="radio"
              onclick={() => dogStore.set(boardId, { coatId: coat.id })}
            ></button>
          {/each}
        </div>
      </div>

      <div class="pick-row">
        <span class="pick-label">Pattern</span>
        <div class="pill-list" role="radiogroup" aria-label="Coat pattern">
          {#each DOG_PATTERNS as pat (pat.id)}
            <button
              type="button"
              class="pill"
              class:active={style.pattern === pat.id}
              aria-checked={style.pattern === pat.id}
              role="radio"
              onclick={() => dogStore.set(boardId, { pattern: pat.id })}
            >
              {pat.name}
            </button>
          {/each}
        </div>
      </div>

      <div class="pick-row">
        <span class="pick-label">Neck</span>
        <div class="pill-list" role="radiogroup" aria-label="Neck accessory">
          {#each DOG_NECK_ACCESSORIES as item (item.id)}
            <button
              type="button"
              class="pill"
              class:active={style.neck === item.id}
              aria-checked={style.neck === item.id}
              role="radio"
              onclick={() => dogStore.set(boardId, { neck: item.id })}
            >
              {item.name}
            </button>
          {/each}
        </div>
      </div>

      <div class="pick-row">
        <span class="pick-label">Head</span>
        <div class="pill-list" role="radiogroup" aria-label="Head accessory">
          {#each DOG_HEAD_ACCESSORIES as item (item.id)}
            <button
              type="button"
              class="pill"
              class:active={style.head === item.id}
              aria-checked={style.head === item.id}
              role="radio"
              onclick={() => dogStore.set(boardId, { head: item.id })}
            >
              {item.name}
            </button>
          {/each}
        </div>
      </div>

      <div class="pick-row">
        <span class="pick-label">Accent</span>
        <div class="swatch-list" role="radiogroup" aria-label="Accessory accent colour">
          {#each DOG_ACCENTS as accent (accent.id)}
            <button
              type="button"
              class="swatch-dot"
              class:active={style.accentId === accent.id}
              style="--dot: {accent.hex}"
              title={accent.name}
              aria-label={accent.name}
              aria-checked={style.accentId === accent.id}
              role="radio"
              onclick={() => dogStore.set(boardId, { accentId: accent.id })}
            ></button>
          {/each}
        </div>
      </div>
    </div>
  </div>
</section>

<style>
  .head-bar {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }

  h2 {
    margin: 0;
  }

  .subtitle {
    margin: 2px 0 0;
    color: var(--text-muted);
    font-size: 13px;
  }

  .head-actions {
    display: flex;
    gap: 8px;
  }

  .customizer {
    display: grid;
    grid-template-columns: 200px 1fr;
    gap: 18px;
    align-items: center;
  }

  .stage {
    display: grid;
    place-items: center;
    height: 128px;
    border-radius: var(--radius);
    background:
      radial-gradient(ellipse 46% 13% at 50% 80%, var(--rug) 0 98%, transparent 100%),
      var(--avatar-bg);
    border: 1px solid var(--border);
  }

  .controls {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .pick-row {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
  }

  .pick-label {
    width: 58px;
    font-size: 13px;
    font-weight: 600;
    color: var(--text-muted);
  }

  .swatch-list {
    display: flex;
    gap: 8px;
    align-items: center;
  }

  .swatch-dot {
    width: 24px;
    height: 24px;
    border-radius: 50%;
    border: 2px solid var(--border);
    background: var(--dot);
    cursor: pointer;
    transition: transform 120ms, box-shadow 120ms;
  }

  .swatch-dot:hover {
    transform: scale(1.1);
  }

  .swatch-dot.active {
    border-color: var(--surface);
    box-shadow: 0 0 0 2px var(--accent);
  }

  .pill-list {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }

  .pill {
    padding: 4px 10px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--surface-2);
    color: var(--text);
    font-size: 12.5px;
    cursor: pointer;
  }

  .pill.active {
    background: var(--accent-soft);
    border-color: var(--accent);
    color: var(--accent);
    font-weight: 600;
  }

  @media (max-width: 680px) {
    .customizer {
      grid-template-columns: 1fr;
    }
  }
</style>
