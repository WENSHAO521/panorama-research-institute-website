import type { APIRoute } from 'astro';
import { announcementsFeed } from '../../../lib/announcementsFeed';

export const GET: APIRoute = ({ site }) => announcementsFeed('zh-cn', site);
