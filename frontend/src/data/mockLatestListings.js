const daysAgo = (days) => new Date(Date.now() - days * 86400000).toISOString()

export const mockListings = [
  {
    id: 1,
    title: 'آپارتمان ۱۲۰ متری، فول امکانات',
    category: 'آپارتمان برای اجاره',
    city: 'تهران',
    province: 'تهران',
    area: 'ستارخان',
    rating: 4.8,
    reviewsCount: 34,
    price: 25000000,
    priceUnit: 'نومان / ماه',
    image: '/images/listing-1.jpg',
    createdAt: daysAgo(3)
  },
  {
    id: 2,
    title: 'خودروی شاسی‌بلند با راننده',
    category: 'خودرو',
    city: 'تهران',
    province: 'تهران',
    area: 'ونک',
    rating: 4.6,
    reviewsCount: 12,
    price: 3500000,
    priceUnit: 'نومان / روز',
    image: '/images/listing-2.jpg',
    createdAt: daysAgo(2)
  },
  {
    id: 3,
    title: 'سالن زیبایی با خدمات کامل',
    category: 'زیبایی و آرایش',
    city: 'تهران',
    province: 'تهران',
    area: 'سعادت‌آباد',
    rating: 4.9,
    reviewsCount: 58,
    price: 450000,
    priceUnit: 'نومان / جلسه',
    image: '/images/listing-3.jpg',
    createdAt: daysAgo(1)
  },
  {
    id: 4,
    title: 'ویزیت دندانپزشکی عمومی',
    category: 'پزشکی و سلامت',
    city: 'تهران',
    province: 'تهران',
    area: 'پاسداران',
    rating: 4.7,
    reviewsCount: 21,
    price: 600000,
    priceUnit: 'نومان / ویزیت',
    image: '/images/listing-4.jpg',
    createdAt: daysAgo(5)
  },
  {
    id: 5,
    title: 'انبار ۲۰۰ متری برای نگهداری کالا',
    category: 'کالا و انبار',
    city: 'کرج',
    province:'البرز',
    area: 'مهرشهر',
    rating: 4.5,
    reviewsCount: 9,
    price: 18000000,
    priceUnit: 'نومان / ماه',
    image: '/images/listing-5.jpg',
    createdAt: daysAgo(7)
  }
]