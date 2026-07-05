<script setup>
defineProps({
  ratings: { type: Object, default: () => ({}) },
  filmwebRating: { type: [String, Number], default: null },
  imdbRating: { type: [String, Number], default: null },
})
</script>

<template>
  <div class="ext-ratings">
    <div v-if="imdbRating" class="ext-rating">
      <span class="source-name">IMDb</span>
      <span class="score" style="color:var(--gold)">&#9733; {{ imdbRating }}</span>
    </div>
    <div v-if="filmwebRating" class="ext-rating">
      <span class="source-name">Filmweb</span>
      <span class="score" style="color:var(--green)">{{ filmwebRating }}</span>
    </div>
    <div v-if="ratings.rotten_tomatoes" class="ext-rating">
      <span class="source-name">Rotten Tomatoes</span>
      <span class="score" style="color:#fa320a">{{ ratings.rotten_tomatoes }}</span>
    </div>
    <div v-if="ratings.metascore" class="ext-rating">
      <span class="source-name">Metascore</span>
      <span class="score">{{ ratings.metascore }}</span>
    </div>
    <div v-for="(value, key) in ratings" :key="key" class="ext-rating"
      v-show="!['rotten_tomatoes', 'metascore'].includes(key)">
      <span class="source-name">{{ key }}</span>
      <span class="score">{{ value }}</span>
    </div>
  </div>
</template>
