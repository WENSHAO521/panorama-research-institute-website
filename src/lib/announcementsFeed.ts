import { getAnnouncements, localizeAnnouncementHref } from '../data/announcements';
import { translate } from '../i18n/dictionary';
import { getLocalizedPath, type Lang } from '../i18n/utils';

const languageCode: Record<Lang, string> = { en: 'en', 'zh-cn': 'zh-CN', 'zh-tw': 'zh-TW' };

const escapeXml = (value: string) =>
  value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');

const rfc822 = (isoDate: string) => new Date(`${isoDate}T00:00:00Z`).toUTCString();

/** RSS 2.0 feed of the announcements in one language. */
export function announcementsFeed(lang: Lang, site: URL | undefined): Response {
  const origin = site ?? new URL('https://research.panorama-sg.com');
  const abs = (path: string) => new URL(path, origin).href;
  const items = getAnnouncements(lang)
    .slice()
    .sort((a, b) => b.date.localeCompare(a.date));

  const itemXml = items
    .map((item) => {
      const link = abs(localizeAnnouncementHref(lang, item.slug));
      return `    <item>
      <title>${escapeXml(item.title)}</title>
      <link>${link}</link>
      <guid isPermaLink="true">${link}</guid>
      <category>${escapeXml(item.tag)}</category>
      <description>${escapeXml(item.summary)}</description>
      <pubDate>${rfc822(item.date)}</pubDate>
    </item>`;
    })
    .join('\n');

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>${escapeXml(translate(lang, 'Panorama Research Institute: announcements'))}</title>
    <link>${abs(getLocalizedPath(lang, '/announcements'))}</link>
    <atom:link href="${abs(getLocalizedPath(lang, '/announcements/feed.xml'))}" rel="self" type="application/rss+xml"/>
    <description>${escapeXml(translate(lang, 'News, notices and calls from Panorama Research Institute.'))}</description>
    <language>${languageCode[lang]}</language>
${items[0] ? `    <lastBuildDate>${rfc822(items[0].date)}</lastBuildDate>\n` : ''}${itemXml}
  </channel>
</rss>
`;
  return new Response(xml, { headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' } });
}
