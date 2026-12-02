<script setup>
import IconUser from '../icons/IconUser.vue'
import IconStore from '../icons/IconStore.vue'
import IconArrow from '../icons/IconArrow.vue'
</script>

<template>
  <div class="actions">
    <RouterLink to="/login" class="actions__login">
      <IconUser class="actions__icon" />
      ورود
    </RouterLink>

    <span class="actions__sep" aria-hidden="true"></span>

    <RouterLink to="/business/login" class="actions__business">
      <IconStore class="actions__icon actions__icon--store" />
      ورود کسب‌وکار
      <IconArrow class="actions__arrow" />
    </RouterLink>
  </div>
</template>

<style scoped>
.actions {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-inline-start: auto;
}

.actions__icon {
  font-size: 22px;
}

.actions__icon--store,
.actions__arrow {
  display: none;
}

.actions__login {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 500;
  color: var(--text-main);
  transition: color 0.25s ease;
}

.actions__login:hover {
  color: var(--gold);
}

.actions__sep {
  width: 1px;
  height: 28px;
  background: var(--line);
}

.actions__business {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 12px 24px;
  border-radius: var(--radius-pill);
  border: 1px solid transparent;
  font-size: 15px;
  font-weight: 500;
  background:
    linear-gradient(rgba(6, 14, 38, 0.9), rgba(6, 14, 38, 0.9)) padding-box,
    linear-gradient(120deg, rgba(227, 182, 118, 0.85), rgba(111, 155, 255, 0.55)) border-box;
  transition: box-shadow 0.3s ease, transform 0.3s ease;
}

.actions__business:hover {
  transform: translateY(-1px);
  box-shadow: 0 8px 26px rgba(227, 182, 118, 0.2);
}

.actions__arrow {
  font-size: 18px;
}

@media (min-width: 901px) {
  .actions__arrow {
    display: block;
    transition: transform 0.25s ease;
  }

  .actions__business:hover .actions__arrow {
    transform: translateX(-3px);
  }
}

@media (max-width: 900px) {
  .actions {
    flex-direction: row;
    gap: 10px;
    margin-inline-start: 0;
  }

  .actions__sep {
    display: none;
  }

  .actions__login {
    order: 0;
    padding: 10px 20px;
    border-radius: var(--radius-pill);
    font-size: 14px;
    font-weight: 600;
    color: var(--text-dark);
    background: linear-gradient(180deg, #f3d9a8, #dcae6f);
    box-shadow: 0 8px 20px rgba(227, 182, 118, 0.22);
  }

  .actions__login:hover {
    color: var(--text-dark);
  }

  .actions__business {
    order: 1;
    padding: 10px 16px;
    font-size: 14px;
  }

  .actions__icon--store {
    display: block;
    font-size: 20px;
  }

  .actions__icon {
    font-size: 20px;
  }
}
</style>
