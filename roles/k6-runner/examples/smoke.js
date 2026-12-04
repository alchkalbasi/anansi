import { sleep } from 'k6';
import http from 'k6/http';

export const options = { vus: 1, duration: '5s' };

export default function () {
  if (__ENV.BASE_URL) {
    http.get(__ENV.BASE_URL);
  } else {
    console.log('k6 smoke check');
  }
  sleep(1);
}
