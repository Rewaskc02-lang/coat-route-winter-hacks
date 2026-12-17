permit (
  principal is Volunteer,
  action == Action::"claim",
  resource is Pickup
) when {
  principal.approved &&
  principal.zone == resource.zone &&
  resource.status == "available"
};

permit (
  principal is Volunteer,
  action in [Action::"details", Action::"release", Action::"collect"],
  resource is Pickup
) when {
  principal.approved &&
  resource.status == "claimed" &&
  resource.claimedBy == principal
};
