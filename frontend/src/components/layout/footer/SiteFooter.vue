<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import footerBanner from '../../../assets/footer/footer-banner.webp'
import IconTelegram from '../../icons/IconTelegram.vue'
import IconInstagram from '../../icons/IconInstagram.vue'
import IconMail from '../../icons/IconMail.vue'

const contacts = [
  {
    key: 'telegram',
    icon: IconTelegram,
    label: 'تلگرام',
    text: '@taima_support',
    href: 'https://t.me/taima_support'
  },
  {
    key: 'instagram',
    icon: IconInstagram,
    label: 'اینستاگرام',
    text: '@taima.official',
    href: 'https://instagram.com/taima.official'
  },
  {
    key: 'mail',
    icon: IconMail,
    label: 'ایمیل',
    text: 'hello@taima.example',
    href: 'mailto:hello@taima.example'
  }
]

// در این صفحه‌ها پس‌زمینه‌ی خود صفحه پشت فوتر ادامه پیدا می‌کند
const route = useRoute()
const clear = computed(() => ['about', 'legal'].includes(route.name))
</script>

<template>
  <footer class="footer" :class="{ 'footer--clear': clear }">
    <div class="footer__frame">
      <div class="footer__inner">
        <img
          class="footer__banner"
          :src="footerBanner"
          alt=""
          width="2172"
          height="724"
          draggable="false"
        />

        <div class="footer__content">
          <h3 class="footer__title">ارتباط با ما</h3>

          <ul class="footer__contacts">
            <li v-for="item in contacts" :key="item.key">
              <a
                class="footer__contact"
                :href="item.href"
                :aria-label="item.label"
                :target="item.key === 'mail' ? null : '_blank'"
                rel="noopener"
              >
                <component :is="item.icon" class="footer__icon" />
                <span class="footer__id">{{ item.text }}</span>
              </a>
            </li>
          </ul>
        </div>
      </div>

      <div class="footer__bar">
        <p class="footer__copy">© ۱۴۰۵ تایما — همه‌ی حقوق محفوظ است.</p>

        <RouterLink to="/legal" class="footer__legal">قوانین و حریم خصوصی</RouterLink>
      </div>
    </div>
  </footer>
</template>

<style scoped>
.footer {
  position: relative;
  z-index: 1;
  padding: 40px var(--page-gutter) 0;
  background:
    radial-gradient(ellipse 60% 100% at 10% 0%, rgba(227, 182, 118, 0.1), transparent 70%),
    #050d26;
}

.footer__frame {
  max-width: 1200px;
  margin-inline: auto;
  overflow: hidden;
}

.footer--clear {
  background: linear-gradient(transparent, rgba(5, 13, 38, 0.75) 55%, rgba(5, 13, 38, 0.9));
}

.footer__inner {
  position: relative;
}

.footer__banner {
  display: block;
  width: 100%;
  height: auto;
  user-select: none;
  pointer-events: none;
}

.footer__content {
  position: absolute;
  top: 53%;
  right: 32%;
  width: 24%;
  display: flex;
  flex-direction: column;
  align-items: center;
  transform: translateY(-50%);
}

.footer__title {
  font-size: clamp(16px, 2.3vw, 30px);
  font-weight: 800;
  line-height: 1.4;
  background: linear-gradient(180deg, #ffffff, #f1dcb4);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.footer__title::after {
  content: '';
  display: block;
  width: 36px;
  height: 3px;
  margin: clamp(6px, 0.9vw, 12px) auto 0;
  background: linear-gradient(90deg, #f1cf98, #c99a5b);
}

.footer__contacts {
  display: flex;
  flex-direction: column;
  gap: clamp(8px, 1.3vw, 18px);
  width: max-content;
  max-width: 100%;
  margin-top: clamp(10px, 1.6vw, 22px);
}

.footer__contact {
  display: flex;
  align-items: center;
  gap: clamp(8px, 1vw, 14px);
  font-size: clamp(10px, 1.25vw, 16px);
  color: #dfe6fa;
  transition: color 0.25s ease;
}

.footer__contact:hover {
  color: var(--gold);
}

.footer__icon {
  flex-shrink: 0;
  font-size: 1.55em;
  color: var(--gold);
  transition: transform 0.25s ease;
}

.footer__contact:hover .footer__icon {
  transform: translateY(-2px);
}

.footer__id {
  direction: ltr;
  unicode-bidi: isolate;
  white-space: nowrap;
  letter-spacing: 0.02em;
}

.footer__bar {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 2px clamp(16px, 3vw, 40px);
  font-size: clamp(12px, 1.05vw, 14px);
  color: var(--text-muted);
  margin-top: -40px;
}

.footer__legal {
  padding: 14px 0;
  transition: color 0.25s ease;
}

.footer__legal:hover {
  color: var(--gold);
}

@media (max-width: 640px) {
  .footer {
    padding-inline: 12px;
  }

  .footer__content {
    top: 50%;
    right: 14%;
    width: 38%;
  }

  .footer__contacts {
    flex-direction: row;
    gap: 16px;
    width: auto;
  }

  .footer__icon {
    font-size: 20px;
  }

  .footer__id {
    display: none;
  }

  .footer__bar {
    flex-direction: column;
    gap: 12px;
    text-align: center;
  }
}
</style>