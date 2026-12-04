<script setup>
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

const socials = contacts.filter((item) => item.key !== 'mail')
</script>

<template>
  <footer class="footer">
    <div class="footer__frame">
      <div class="footer__inner">
        <img
          class="footer__banner"
          src="/footer/footer-banner.webp"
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

        <nav class="footer__links" aria-label="پیوندهای فوتر">
          <RouterLink to="/terms">قوانین و مقررات</RouterLink>
          <RouterLink to="/privacy">حریم خصوصی</RouterLink>
        </nav>

        <div class="footer__social">
          <a
            v-for="item in socials"
            :key="item.key"
            class="footer__social-link"
            :href="item.href"
            :aria-label="item.label"
            target="_blank"
            rel="noopener"
          >
            <component :is="item.icon" />
          </a>
        </div>
      </div>
    </div>
  </footer>
</template>

<style scoped>
.footer {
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
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 2px clamp(16px, 3vw, 40px);
  font-size: clamp(12px, 1.05vw, 14px);
  color: var(--text-muted);
  margin-top: -40px;
}

.footer__links {
  display: flex;
  gap: clamp(16px, 2.4vw, 32px);
}

.footer__links a {
  transition: color 0.25s ease;
}

.footer__links a:hover {
  color: var(--gold);
}

.footer__social {
  display: flex;
  gap: 12px;
}

.footer__social-link {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  font-size: 20px;
  color: var(--text-main);
  transition: color 0.25s ease, border-color 0.25s ease, transform 0.25s ease;
}

.footer__social-link:hover {
  color: var(--gold);
  transform: translateY(-2px);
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