<template>
  <div class="her-busy-loader" role="status" aria-live="polite">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" :srcset="'/assets/heavy_equipment_rental/branding/crane-loader-still.png'" />
      <img :src="'/assets/heavy_equipment_rental/branding/crane-loader.gif'" alt="" width="480" height="405" />
    </picture>
    <span>Loading…</span>
  </div>
</template>

<style scoped>
.her-busy-loader {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 24px;
  border: 1px solid #dce1e5;
  border-radius: 12px;
  background: #fff;
  color: #596572;
  box-shadow: 0 4px 20px rgb(32 37 43 / 8%);
  font-size: 13px;
}
picture { display: block; }
img { display: block; width: min(180px, 50vw); height: auto; aspect-ratio: 480 / 405; object-fit: contain; }
</style>
