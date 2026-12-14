module bench;
  reg signed [7:0] a,b;
  wire signed [7:0] y;
  integer i,j,expected,passed;
  sat_add dut(.a(a),.b(b),.y(y));
  initial begin
    passed=0;
    for (i=-128; i<=127; i=i+1) begin
      for (j=-128; j<=127; j=j+1) begin
        a=i;
        b=j;
        #1;
        expected=i+j;
        if (expected>127) expected=127;
        if (expected< -128) expected=-128;
        if (y === expected[7:0]) passed=passed+1;
      end
    end
    $display("PASS_COUNT=%0d", passed);
    $finish;
  end
endmodule
