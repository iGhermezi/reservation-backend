// Shape of one popular listing (this is what the backend should return):
// {
//   id, title,
//   location        -> province / city text ("مازندران")
//   distanceKm      -> optional, distance from the visitor (null = hidden)
//   rating, reviewsCount,
//   discountPercent -> optional, 0 / null = no badge
//   images          -> array of urls, the card shows 1/N and can cycle them
// }
const gallery = (...ids) => ids.map((id) => `/images/listing-${id}.jpg`)

export const mockPopularListings = [
  {
    id: 101,
    title: 'ویلا استخردار مدرن',
    location: 'مازندران',
    distanceKm: 150,
    rating: 4.8,
    reviewsCount: 240,
    discountPercent: 20,
    images: gallery(1, 2, 3, 4, 5)
  },
  {
    id: 102,
    title: 'سوئیت لوکس رو به دریا',
    location: 'گیلان',
    distanceKm: 320,
    rating: 4.9,
    reviewsCount: 186,
    discountPercent: 15,
    images: gallery(2, 3, 4)
  },
  {
    id: 103,
    title: 'کلبه چوبی جنگلی',
    location: 'مازندران',
    distanceKm: 170,
    rating: 4.7,
    reviewsCount: 129,
    discountPercent: 0,
    images: gallery(3, 4, 5, 1)
  },
  {
    id: 104,
    title: 'ویلای دوبلکس با باغ بزرگ',
    location: 'البرز',
    distanceKm: 60,
    rating: 4.6,
    reviewsCount: 97,
    discountPercent: 10,
    images: gallery(4, 5)
  },
  {
    id: 105,
    title: 'آپارتمان مبله نزدیک ساحل',
    location: 'مازندران',
    distanceKm: 210,
    rating: 4.5,
    reviewsCount: 73,
    discountPercent: 25,
    images: gallery(5, 1, 2)
  },
  {
    id: 106,
    title: 'اقامتگاه بوم‌گردی کوهستانی',
    location: 'گیلان',
    distanceKm: 280,
    rating: 4.8,
    reviewsCount: 64,
    discountPercent: null,
    images: gallery(1, 3)
  }
]