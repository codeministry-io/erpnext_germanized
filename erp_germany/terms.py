"""The app's own terms in messages: a DocType, a role, a label of the app. A message translates a Term and shows any
other value as it is, so that a value a user entered is never translated because it happens to equal a text."""


class Term(str):
	__slots__ = ()
