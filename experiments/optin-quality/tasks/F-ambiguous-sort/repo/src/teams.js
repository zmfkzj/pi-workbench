// Team listing for the operations console: teams by name, with member counts.
import { sortByText } from "./collate.js";
import { getDirectory } from "./store.js";

export function listTeams(directory = getDirectory()) {
  const members = new Map();
  for (const user of directory.users) members.set(user.team, (members.get(user.team) ?? 0) + 1);
  return sortByText(directory.teams, (team) => team.name).map((team) => ({ ...team, members: members.get(team.id) ?? 0 }));
}
