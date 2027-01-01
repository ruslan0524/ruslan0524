import bot from 'lucide-static/icons/bot.svg?raw';
import chartColumn from 'lucide-static/icons/chart-column.svg?raw';
import check from 'lucide-static/icons/check.svg?raw';
import checkCheck from 'lucide-static/icons/check-check.svg?raw';
import chevronLeft from 'lucide-static/icons/chevron-left.svg?raw';
import chevronRight from 'lucide-static/icons/chevron-right.svg?raw';
import chevronDown from 'lucide-static/icons/chevron-down.svg?raw';
import clock from 'lucide-static/icons/clock.svg?raw';
import droplets from 'lucide-static/icons/droplets.svg?raw';
import dumbbell from 'lucide-static/icons/dumbbell.svg?raw';
import flame from 'lucide-static/icons/flame.svg?raw';
import pencil from 'lucide-static/icons/pencil.svg?raw';
import play from 'lucide-static/icons/play.svg?raw';
import plus from 'lucide-static/icons/plus.svg?raw';
import send from 'lucide-static/icons/send.svg?raw';
import sparkles from 'lucide-static/icons/sparkles.svg?raw';
import timer from 'lucide-static/icons/timer.svg?raw';
import trash from 'lucide-static/icons/trash-2.svg?raw';
import user from 'lucide-static/icons/user.svg?raw';
import volume from 'lucide-static/icons/volume-2.svg?raw';
import volumeX from 'lucide-static/icons/volume-x.svg?raw';
import x from 'lucide-static/icons/x.svg?raw';
import zap from 'lucide-static/icons/zap.svg?raw';

const all = { bot, 'chart-column': chartColumn, check, 'check-check': checkCheck, 'chevron-left': chevronLeft, 'chevron-right': chevronRight, 'chevron-down': chevronDown, clock, droplets, dumbbell, flame, pencil, play, plus, send, sparkles, timer, 'trash-2': trash, user, 'volume-2': volume, 'volume-x': volumeX, x, zap };

export const icon = (name, cls = 'w-4 h-4') =>
  (all[name] || '').replace(/<!--[\s\S]*?-->/, '').replace(/class="[^"]*"/, '').replace('<svg', `<svg aria-hidden="true" class="${cls}"`).replace(/\s(width|height)="24"/g, '').trim();

export function drawIcons() {
  document.querySelectorAll('i[data-lucide]').forEach(el => { el.outerHTML = icon(el.dataset.lucide, el.className); });
}
