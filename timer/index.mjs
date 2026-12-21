// Zapiqo posting clock (2026-12-22). GitHub's own schedule starts late or not at all (2026-12-21 it skipped whole days
// in another project), so this Cloudflare 5-minute cron starts the posting job on time: story 08:15 IST, poster 18:15 IST,
// each with backups 30 and 90 minutes later. zs.py posts each kind at most once a day and still obeys AUTO_POST.
const REPO = 'zapiqo4u-gif/zapiqo-social-automation';
export function due(ms, slots = 'story@08:15,poster@18:15') {
  const ist = new Date(ms + 330 * 60000), m = ist.getUTCHours() * 60 + ist.getUTCMinutes();
  return slots.split(',').map(x => x.split('@')).filter(([, t]) => {
    const [h, mi] = t.split(':').map(Number), d = m - (h * 60 + mi); return [0, 30, 90].some(x => d >= x && d < x + 5);
  }).map(([k]) => k);
}
export default {
  async scheduled(e, env, ctx) {
    if (!env.GH_DISPATCH_TOKEN) return;
    for (const kind of due(e.scheduledTime, env.POST_SLOTS))
      ctx.waitUntil(fetch(`https://api.github.com/repos/${REPO}/actions/workflows/publish.yml/dispatches`, {
        method: 'POST', body: JSON.stringify({ ref: 'main', inputs: { kind } }),
        headers: { authorization: `Bearer ${env.GH_DISPATCH_TOKEN}`, accept: 'application/vnd.github+json', 'user-agent': 'zapiqo-timer' } }));
  },
  async fetch() { return new Response('zapiqo timer', { status: 200 }); },
};
