import { sleep } from 'k6';

export const options = { vus: 1, duration: '5s' };

export default function () {
  console.log('k6 smoke check');
  sleep(1);
}
