// Your Channel paper-and-print type family (docs/rules/04_STYLE.md part C): one bold serif for text,
// one heavy condensed face for titles, a typewriter face for typed labels. Second Channel does not use this file.
import {loadFont as loadSerif} from '@remotion/google-fonts/SourceSerif4';
import {loadFont as loadSerifI} from '@remotion/google-fonts/SourceSerif4';
import {loadFont as loadDisplay} from '@remotion/google-fonts/DMSerifDisplay';
import {loadFont as loadAnton} from '@remotion/google-fonts/Anton';
import {loadFont as loadType} from '@remotion/google-fonts/SpecialElite';

export const uSerif = loadSerif('normal', {weights: ['400', '600', '700', '900'], subsets: ['latin']}).fontFamily;
loadSerifI('italic', {weights: ['400', '600'], subsets: ['latin']});
export const uDisplay = loadDisplay('normal', {weights: ['400'], subsets: ['latin']}).fontFamily;
export const uCond = loadAnton('normal', {weights: ['400'], subsets: ['latin']}).fontFamily;
export const uType = loadType('normal', {weights: ['400'], subsets: ['latin']}).fontFamily;
