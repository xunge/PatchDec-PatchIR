; Example: accept x < 5.
define i32 @f(i32 %x) {
entry:
  %ok = icmp slt i32 %x, 5
  br i1 %ok, label %accept, label %reject
accept:
  %result = add i32 %x, 1
  ret i32 %result
reject:
  ret i32 0
}
