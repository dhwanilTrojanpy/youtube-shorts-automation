// Registers RoomWalk alone. Root.tsx loads Google fonts over the network for the other compositions; this entry does not:
//   npx remotion render src/roomWalkEntry.ts RoomWalk out.mp4 --props=room_walk_test_props.json
import {registerRoot} from 'remotion';
import {RoomWalkComposition} from './RoomWalk';

registerRoot(() => RoomWalkComposition);
