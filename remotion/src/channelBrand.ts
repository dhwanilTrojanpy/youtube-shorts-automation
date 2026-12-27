// Your channel's name and mark. Change these four lines, then render the brand kit:
//   .venv/bin/python tools/longform_brand.py
// The wordmark is set in capitals as two parts; the second part sits on the highlighter stroke.
export const CHANNEL_NAME = 'Your Channel';
export const CHANNEL_MARK = 'YC';            // two or three letters for the avatar, the corner bug and the watermark
export const CHANNEL_TAGLINE = 'The story behind the story.';
const words = CHANNEL_NAME.toUpperCase().split(' ');
export const WORD_1 = words.length > 1 ? words.slice(0, -1).join(' ') : '';
export const WORD_2 = words[words.length - 1];
