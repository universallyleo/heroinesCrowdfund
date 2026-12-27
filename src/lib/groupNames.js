export function groupId(name) {
	return name.toLowerCase() === 'madoromi' ? 'madoromi' : name;
}

export function groupName(id, compact = false) {
	return groupId(id) === 'madoromi' ? (compact ? 'MADOROMI' : 'MADOROMI-マドロミ-') : id;
}
