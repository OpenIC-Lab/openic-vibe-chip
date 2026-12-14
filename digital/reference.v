module sat_add(input signed [7:0] a,b, output signed [7:0] y);
  wire signed [8:0] sum = {a[7],a} + {b[7],b};
  assign y = sum > 9'sd127 ? 8'h7f : sum < -9'sd128 ? 8'h80 : sum[7:0];
endmodule
