<template>
  <div class="min-h-dvh grid place-items-center p-6 text-center">
    <div>
      <p class="text-6xl font-extrabold text-accent num">404</p>
      <h1 class="text-xl font-bold mt-4">This page doesn't exist</h1>
      <p class="text-muted mt-1">The link may be old or mistyped.</p>
      <RouterLink :to="{ name: 'dashboard' }" class="btn-primary mt-6">Go to dashboard</RouterLink>
    </div>
  </div>
</template>
