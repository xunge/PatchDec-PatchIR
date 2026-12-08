; Example: accept x < 6.
define i32 @f(i32 %input) {
start:
  %guard = icmp slt i32 %input, 6
  br i1 %guard, label %good, label %bad
good:
  %answer = add i32 %input, 1
  ret i32 %answer
bad:
  ret i32 0
}
